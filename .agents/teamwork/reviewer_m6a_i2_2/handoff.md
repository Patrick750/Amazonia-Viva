# Hard Handoff Report — `reviewer_m6a_i2_2` (`M6a_p1_backend_ops` Iteration 2 Review & Completeness Audit)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2, Step c — 2nd Independent Review & Adversarial Critique)
- **Timestamp (UTC)**: `2026-12-12T15:32:00Z`
- **Verdict**: **REQUEST_CHANGES**
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Integrity Check**: No integrity violations detected (`worker_m6a_i2` accurately reported absent `django`/`rest_framework`/`openpyxl` runtimes; no hardcoded results, dummy logic, or fabricated verification outputs).

---

## Review Summary

**Verdict**: **REQUEST_CHANGES**

All Iteration 2 Ops, Dockerfile, Nginx CSP, Deploy CI, Documentation, Excel/OOXML hardening, `request.data` dict guards, `DetalleFeedbackHardeningTests`, and `DeploySecuritySettingsTests` fixes implemented by `worker_m6a_i2` are verified sound and compliant with `M6a` ownership boundaries. **However, adversarial stress-testing of `autenticacion/throttles.py` against `autenticacion/tests.py` uncovered a deterministic runtime test failure in Python 3.12+ (`.github/workflows/deploy.yml:89` and `amazoniaviva/Dockerfile:1`)**:

- **[Critical] `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` uses `REMOTE_ADDR='203.0.113.5'` (RFC 5737 TEST-NET-3) as a "public" IP, which has `is_private == True` in Python 3.12 and Python 3.14** (`autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`). `CredentialsThrottle.get_ident()` therefore trusts `HTTP_X_FORWARDED_FOR='1.2.3.4'` and returns `'1.2.3.4'` instead of `'203.0.113.5'`, causing a guaranteed `AssertionError` in `python manage.py test autenticacion --noinput`.

---

## 1. Observation

### 1.1 Local Verification Commands Executed (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)
4. `head -n 5 README.md` → line 3: `Versión: **5.28.1**` (exit `0`)
5. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
6. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 3.143s` / `OK` (exit `0`)
7. Python AST parse across all non-scratch `.py` files → `AST_OK: 80` (exit `0`)
8. `python3 -c "import yaml; d = yaml.safe_load(open('.github/workflows/deploy.yml', encoding='utf-8')); print('YAML_OK:', list(d.keys()), d[True])"` → `YAML_OK: ['name', True, 'permissions', 'concurrency', 'jobs'] {'workflow_run': {'workflows': ['Version Bump on Merge'], 'types': ['completed'], 'branches': ['main']}, 'workflow_dispatch': None}` (exit `0`)
9. `deploy.yml` pinned SHA & `main`-only trigger script → `All deploy.yml actions pinned to 40-char SHAs and main-only trigger verified` (exit `0`)
10. `nginx.conf` brace & header inheritance script → `Locations count: 9`, `Server headers count: 6`, all 6 `location` blocks with `add_header` (`/index.html`, `/sw.js`, `/manifest.webmanifest`, `/assets/`, `/icons/`, `/`) preserve all 6 server security headers verbatim (exit `0`)
11. `frontend_project/Dockerfile` `sed` ordering script → line 40 confirmed: `&& sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \`, producing `pid /tmp/nginx.pid;` for both `/run/nginx.pid` and `/var/run/nginx.pid` (exit `0`)
12. `CredentialsThrottle` Python 3.14 simulation on `autenticacion/tests.py:4009` input:
    - `ipaddress.ip_address('203.0.113.5').is_private` → `True` (`is_global: False`)
    - `get_ident('203.0.113.5', '1.2.3.4', 1)` → `'1.2.3.4'` (NOT `'203.0.113.5'`)
    - `ipaddress.ip_address('8.8.8.8').is_private` → `False` (`is_global: True`)

### 1.2 Direct File Observations across I1 + I2 Scope

1. **Ops / Dockerfile / Nginx / CI (`.github/workflows/deploy.yml`, `frontend_project/Dockerfile`, `frontend_project/nginx.conf`)**:
   - `frontend_project/Dockerfile:40`: `/var/run/nginx.pid` is ordered before `/run/nginx.pid`; all 11 `VITE_*` `ARG`/`ENV`s match `frontend_project/src/`; `npm ci`, `setcap 'cap_net_bind_service=+ep'`, non-root `USER nginx`, `EXPOSE 80`, `HEALTHCHECK` intact.
   - `frontend_project/nginx.conf:1-116`: strict production CSP preserved (`connect-src 'self' https://api.adsoproject.dev https://nominatim.openstreetmap.org https://tile.openstreetmap.org https://*.tile.openstreetmap.org;`, `geolocation=(self)`), and all 6 `location` blocks defining `add_header` replicate all 6 security headers.
   - `.github/workflows/deploy.yml:1-202`: valid YAML, `main`-only `workflow_run` & `workflow_dispatch` branch guard, all 7 unique actions (9 `uses:` lines) pinned to 40-char commit SHAs, atomic `pg_dump -Fc -Z 6` via `.tmp` + `test -s` + `mv`, `migrate --noinput`, `staticfiles.json` check, and all 5 idempotent seeds (`seed_groups`, `seed_actividades`, `seed_estandar_paquetes`, `seed_categorias_paquetes`, `seed_categorias_productos`).

2. **Documentation (`documentacion/despliegue-y-operacion.md`)**:
   - `documentacion/despliegue-y-operacion.md:44-46` explicitly documents:
     - Updating `connect-src` in `frontend_project/nginx.conf` plus `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` in `.env` when overriding `VITE_API_URL` (`vars.VITE_API_URL` / `--build-arg VITE_API_URL`) for staging/custom domains.
     - Requiring `secrets.DOCKER_USERNAME` in `.github/workflows/deploy.yml` to match the `patrick190` namespace in `docker-compose.yml` (`patrick190/amazoniaviva_backend`, `patrick190/amazoniaviva_frontend`).

3. **Bulk Excel/CSV & Dict Guards (`views_productos.py`, `views.py`, `compras.py`, `uploads.py`)**:
   - `autenticacion/views_productos.py:134-173` (`CargaMasivaProductosAPIView.get`): wrapped in `try ... finally: wb.close()`, bare `except:` replaced with `except Exception:`.
   - `autenticacion/views_productos.py:238-246` & `autenticacion/views.py:764-772`: `stock` and `capacidad` both reject `> 2147483647` (PostgreSQL int32 max) cleanly into row `errores`.
   - `autenticacion/views_productos.py:338-375` & `autenticacion/views.py:960-997`: `.xlsx` `load_workbook` / `ws.iter_rows` wrapped to re-raise `(Http404, APIException)` and return HTTP `400` on `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)`.
   - `isinstance(request.data, dict)` guards verified on `NewPack.post` (`views.py:415-419` with scalar `nombre_val`), `UpdatePack.put` (`views.py:445-457` with scalar `nombre_val`), `ProcesarPagoView.post` (`views.py:2117-2118`), `procesar_compra` (`compras.py:86-87`), `ProductosAPIView.post` (`views_productos.py:61-67` with `getlist` vs dict `.get()`), and `ProductoDetalleAPIView.put` (`views_productos.py:98-103` with `getlist` vs dict `.get()`).
   - `CatalogoTours` (`views.py:1026-1150`) and `CatalogoProductos` (`views.py:1215-1280+`) response contracts remain preserved.

4. **`autenticacion/throttles.py` & `autenticacion/tests.py`**:
   - `autenticacion/throttles.py:43-69`: `_parse_ip` unwraps `ipv4_mapped`, `get_ident` normalizes `REMOTE_ADDR`, parses only `candidates[-trusted_proxies:]`, ignores untrusted leftmost hops, and falls back to `str(remote_ip)` if any trusted hop fails parsing.
   - `autenticacion/tests.py:3641-3716` (`DetalleFeedbackHardeningTests`): duplicate `ExperienciaCalificacion.objects.create` removed; sequential `POST` updates (`2.00` -> `4.00`, `count() == 1`) + `MagicMock` `select_for_update` test (`test_legacy_duplicate_queryset_cleaned_safely`) match `vistas_experiencias.py:252-273`.
   - `autenticacion/tests.py:3902-3959` (`UploadZipAndExcelValidationTests`): template `GET` (`200`), corrupted `.xlsx` XML (`400`), and `2147483648` overflow rejection (`creados == 0`, `len(errores) == 1`, `200`) align with `views_productos.py` & `views.py`.
   - `autenticacion/tests.py:4160` (`DeploySecuritySettingsTests`): `SECRET_KEY='test-deploy-secret-key-with-distinct-chars-0123456789-abcdef'` (`60` chars, `25` distinct chars) satisfies `security.W009`.
   - **CRITICAL DEFECT FOUND — `autenticacion/tests.py:4009-4010` vs `autenticacion/throttles.py:61`**:
     ```python
     4009:         req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
     4010:         self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
     ```
     In Python 3.12 (`.github/workflows/deploy.yml:89`, `amazoniaviva/Dockerfile:1`) and Python 3.14, `203.0.113.0/24` (RFC 5737 TEST-NET-3) is in `ipaddress._IPv4Constants._private_networks`, so `ipaddress.ip_address('203.0.113.5').is_private` evaluates to `True`. Thus `get_ident(req_public)` enters the `trusted_proxies` XFF branch and returns `'1.2.3.4'`, failing `assertEqual('1.2.3.4', '203.0.113.5')`.

---

## Findings

### [Critical] Finding 1 — `EndpointValidationAndCarryForwardTests` fails deterministically in Python 3.12+ because `203.0.113.5` has `is_private == True`
- **What**: `test_credentials_throttle_trusted_proxy_ip_extraction` asserts `throttle.get_ident(req_public) == '203.0.113.5'` when `REMOTE_ADDR='203.0.113.5'` and `HTTP_X_FORWARDED_FOR='1.2.3.4'` under `TRUSTED_PROXY_COUNT=1`.
- **Where**: `autenticacion/tests.py:4009-4010` (interacting with `autenticacion/throttles.py:61`)
- **Why**: Since Python 3.11.4 / 3.12 (`deploy.yml:89` uses `python-version: '3.12'`; `amazoniaviva/Dockerfile:1` uses `python:3.12-slim`), Python's `ipaddress` defines `.is_private == True` for all non-globally-reachable IANA special-purpose ranges except `100.64.0.0/10`, including RFC 5737 TEST-NET-3 (`203.0.113.0/24`). Consequently, `(remote_ip.is_private or remote_ip.is_loopback)` is `True` for `'203.0.113.5'`, causing `get_ident` to trust `HTTP_X_FORWARDED_FOR` and return `'1.2.3.4'`, crashing `python manage.py test autenticacion --noinput` in CI.
- **Suggestion**:
  1. In `autenticacion/tests.py:4009-4010`, replace `'203.0.113.5'` with a genuinely globally-routable IP (e.g., `'8.8.8.8'` or `'93.184.216.34'`, where `is_private` is `False` and `is_global` is `True`), and also assert `REMOTE_ADDR='::ffff:8.8.8.8'` with `HTTP_X_FORWARDED_FOR='1.2.3.4'` returns `'8.8.8.8'`.
  2. Optionally in `autenticacion/throttles.py:61`, consider restricting trusted proxy `REMOTE_ADDR` checks to actual local/private proxy networks (RFC 1918 `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, loopback `127.0.0.0/8`, `::1/128`, link-local `169.254.0.0/16`, `fe80::/10`, ULA `fc00::/7`) rather than relying on `ipaddress.is_private` (which varies across Python versions on documentation/special ranges). Note that if (1) is applied, even the current `is_private or is_loopback` check passes cleanly in Python 3.12+.

---

## Adversarial Challenge Report

**Overall risk assessment**: **HIGH** (guaranteed CI test failure until Finding 1 is fixed; low risk on Ops/Excel/Dockerfile/Docs)

| # | Severity | Assumption Challenged | Attack / Failure Scenario | Blast Radius | Mitigation |
|---|---|---|---|---|---|
| 1 | **Critical** | `203.0.113.5` (TEST-NET-3) has `ipaddress.is_private == False` in Python 3.12+ | `CredentialsThrottle.get_ident` sees `is_private == True` for `'203.0.113.5'` and extracts `'1.2.3.4'` from `XFF` instead of returning `'203.0.113.5'` | `python manage.py test autenticacion` deterministically fails in CI (`python-version: '3.12'`) | Use a global IP (`'8.8.8.8'` / `'93.184.216.34'`) in `tests.py:4009-4010` (and optionally narrow `_is_trusted_proxy_ip` in `throttles.py`) |
| 2 | **Low** | Malformed leftmost `XFF` or mapped IPv6 bypasses throttle | Tested `'invalid, 198.51.100.20'`, `'1.2.3.4, invalid'`, `'::ffff:172.18.0.10'`, `'::1'`, `TRUSTED_PROXY_COUNT=0/-1/2` in Python 3.14 | Properly extracts trusted hop or falls back to normalized `remote_ip` | Pass (`tests.py:4006-4047` except line 4009) |
| 3 | **Low** | Corrupted `.xlsx` or int32 overflow crashes bulk upload with `500` | Tested ZIP with `xl/workbook.xml = b'<broken'` and `stock`/`capacidad = 2147483648` | Returns `400` on XML parse errors and row `errores` (`200`, `creados=0`) on overflow | Pass (`views_productos.py`, `views.py`) |
| 4 | **Low** | `/run/nginx.pid` sed matches suffix of `/var/run/nginx.pid` | Simulated `sed` substitution order on both PID paths | Both rewrite cleanly to `/tmp/nginx.pid` | Pass (`frontend_project/Dockerfile:40`) |

### Verified Claims (`worker_m6a_i2`)
- `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → **PASS**
- `git branch --show-current` == `docs/mej-005-pagos` → **PASS**
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` → **PASS**
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests — OK` → **PASS**
- Python AST parse across 80 non-scratch `.py` files → `AST_OK: 80` → **PASS**
- `yaml.safe_load('.github/workflows/deploy.yml')` → **PASS**
- Ownership boundaries (`VERSION`, `CHANGELOG.md`, `package*.json`, `README.md:3`, `CatalogoTours`, `CatalogoProductos`, `frontend_project/src/**`) → **PASS**
- `frontend_project/Dockerfile:40`, `frontend_project/nginx.conf`, `documentacion/despliegue-y-operacion.md:44-46` → **PASS**
- `autenticacion/tests.py` runtime soundness across all tests → **FAIL** (Finding 1 at `autenticacion/tests.py:4009-4010`)

---

## 2. Logic Chain

1. From Observation 1.1(12) and 1.2(4), Python 3.12 (configured in `.github/workflows/deploy.yml:89` and `amazoniaviva/Dockerfile:1`) and Python 3.14 classify `203.0.113.0/24` (TEST-NET-3) in `ipaddress._IPv4Constants._private_networks` with `.is_private == True`.
2. Because `autenticacion/throttles.py:61` checks `(remote_ip.is_private or remote_ip.is_loopback)`, calling `throttle.get_ident(req_public)` in `autenticacion/tests.py:4009` with `REMOTE_ADDR='203.0.113.5'` and `HTTP_X_FORWARDED_FOR='1.2.3.4'` enters the trusted-proxy branch and returns `'1.2.3.4'`, failing line `4010`'s `assertEqual(..., '203.0.113.5')`.
3. Although all other Iteration 2 fixes (`Dockerfile:40`, `nginx.conf`, `deploy.yml`, `despliegue-y-operacion.md`, `views_productos.py`, `views.py`, `compras.py`, `throttles.py` XFF slicing, `DetalleFeedbackHardeningTests`, and `DeploySecuritySettingsTests` `SECRET_KEY`) are verified sound, this deterministic CI test failure requires **REQUEST_CHANGES** before `M6a_p1_backend_ops` can pass Gate.

---

## 3. Caveats

1. **Django / DRF / OpenPyXL / Docker / Nginx Absent in Host Sandbox**: `django`, `rest_framework`, and `openpyxl` are not installed in `/usr/bin/python3`, and `docker`/`nginx` are unavailable here, so live `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, `manage.py test autenticacion --noinput`, and `docker build` / `nginx -t` remain to be executed in CI / host runtime (`M7_validation_certification`).

---

## 4. Conclusion

**Verdict: REQUEST_CHANGES**. Before approving `M6a_p1_backend_ops`:
1. Update `autenticacion/tests.py:4009-4010` (`req_public`) to use a genuinely globally-routable IP (e.g., `'8.8.8.8'` or `'93.184.216.34'`) instead of `'203.0.113.5'` (and optionally also assert `'::ffff:8.8.8.8'` -> `'8.8.8.8'`).
2. (Optional defense-in-depth) Narrow `autenticacion/throttles.py:61` to RFC 1918 / loopback / link-local / ULA proxy networks instead of `remote_ip.is_private` if consistent behavior across documentation/special-purpose IP blocks is desired.

---

## 5. Verification Method

After `autenticacion/tests.py:4009-4010` is fixed, verify via:
1. **Local static & throttle logic checks**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests — OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"
   ```
2. **CI / Docker runtime checks (Python 3.12 + PostgreSQL)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` still failing on `req_public` (`203.0.113.5` or `1.2.3.4 != ...`).
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
