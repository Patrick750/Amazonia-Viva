# Hard Handoff Report — `reviewer_m6a_i3_2` (`M6a_p1_backend_ops` Iteration 3 Review & Full Readiness Audit)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step c — 2nd Independent Review & Adversarial Critique)
- **Timestamp (UTC)**: `2026-12-12T15:42:00Z`
- **Verdict**: **APPROVE**
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)
- **Integrity Check**: No integrity violations detected (`worker_m6a_i3` accurately reported absent `django` runtime on host; `autenticacion/throttles.py` and `autenticacion/tests.py` implement genuine CIDR proxy trust logic and real regression assertions without hardcoded results, dummy stubs, or fabricated verification outputs).

---

## Review Summary

**Verdict**: **APPROVE**

`worker_m6a_i3`'s Iteration 3 remediation in `autenticacion/throttles.py` and `autenticacion/tests.py` resolves the deterministic Python 3.12+ CI failure flagged in Iteration 2 (`203.0.113.5` `is_private == True`), eliminates Python-version-dependent `ipaddress.is_private` drift via explicit `_TRUSTED_PROXY_NETWORKS` CIDRs, and preserves inheritance across all throttle subclasses (`AuthEmailThrottle`, `RegistroThrottle`, `TokenRefreshThrottle`, `AdminLoginThrottle`). Independent re-verification across Ops, CI, Documentation, Backend, and Migrations (`I1 + I2 + I3`) confirms `M6a_p1_backend_ops` is ready to advance to `M7_validation_certification` (CI/Docker runtime validation).

---

## 1. Observation

### 1.1 Local Verification Commands Executed Directly (Verbatim)

1. **Protected `main` SHA & active branch**:
   - `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
   - `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
   - `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)

2. **Versioning & `tests/` unit tests**:
   - `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
   - `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 2.922s` / `OK` (exit `0`)

3. **Python AST parse across all non-scratch `.py` files**:
   - `python3 -B -c "import ast, pathlib ..."` → `AST_OK: 80` (exit `0`)

4. **YAML & CI/Nginx static checks**:
   - `yaml.safe_load('.github/workflows/deploy.yml')` → `DEPLOY_YAML_OK: ['name', True, 'permissions', 'concurrency', 'jobs'] {'workflow_run': {'workflows': ['Version Bump on Merge'], 'types': ['completed'], 'branches': ['main']}, 'workflow_dispatch': None}` (exit `0`)
   - `yaml.safe_load('docker-compose.yml')` → `COMPOSE_YAML_OK: ['frontend', 'backend', 'scheduler', 'backup', 'db']` (exit `0`)
   - `.github/workflows/deploy.yml` `uses:` SHA check → `DEPLOY_USES_PINNED: 9` (all 9 `uses:` lines pinned to 40-char commit SHAs) (exit `0`)
   - `frontend_project/nginx.conf` brace & security header check → `NGINX_LOCATIONS: 9`, `NGINX_HEADERS_REPLICATED_OK` (exit `0`)

5. **Direct `autenticacion/throttles.py` load & 31-case adversarial throttle probe** (stubbing Django/DRF modules in memory to execute the real `autenticacion/throttles.py` code directly):
   - Class inheritance check:
     `CLASSES_INHERITANCE: {'CredentialsThrottle': ['BaseThrottle'], 'AuthEmailThrottle': ['CredentialsThrottle'], 'RegistroThrottle': ['CredentialsThrottle'], 'TokenRefreshThrottle': ['CredentialsThrottle'], 'AdminLoginThrottle': ['CredentialsThrottle']}`
   - Verified none of the 4 subclasses override `get_ident` or `_parse_ip`.
   - Verified all 31 edge cases across `CredentialsThrottle`, `AdminLoginThrottle`, and `TokenRefreshThrottle`:
     - Trusted proxy (`_is_trusted_proxy_ip == True`, extracts XFF): `'::ffff:127.0.0.1'` (`1.2.3.4`), `'172.18.0.10'` (`198.51.100.20`), `'::ffff:172.18.0.10'` (`198.51.100.20`), `'fc00::1'` (`198.51.100.20`), `'fd12::1'` (`198.51.100.20`), `'fe80::1'` (`198.51.100.20`), `'::1'` (`2001:db8::1`), `'10.0.0.5'` (`198.51.100.20`), `'192.168.1.1'` (`198.51.100.20`), `'169.254.169.254'` (`198.51.100.20`).
     - Non-trusted / global / special-purpose (`_is_trusted_proxy_ip == False`, ignores XFF and returns normalized `remote_ip`): `'::ffff:203.0.113.5'` (`203.0.113.5`), `'203.0.113.5'` (`203.0.113.5`), `'8.8.8.8'` (`8.8.8.8`), `'::ffff:8.8.8.8'` (`8.8.8.8`), `'100.64.0.1'` (`100.64.0.1`), `'2001:db8::1'` (`2001:db8::1`), `'172.15.255.255'` (`172.15.255.255`), `'172.32.0.1'` (`172.32.0.1`), `'198.51.100.20'` (`198.51.100.20`), `'192.0.2.1'` (`192.0.2.1`), `'0.0.0.0'` (`0.0.0.0`).
     - Malformed / boundary `XFF` & `TRUSTED_PROXY_COUNT` (`0`, `-1`, `2`, `len < trusted_proxies`, `'::ffff:198.51.100.20'`, `''` → `'unknown'`, `'not-an-ip'` → `'not-an-ip'`), plus IPv6 zone ID `'fe80::1%eth0'` → `'1.2.3.4'` (`ZONE_ID_HANDLED: 1.2.3.4`).
     - Output: `ALL_ADVERSARIAL_THROTTLE_CASES_PASSED: 31` (exit `0`).

6. **Remaining `is_private` / `is_loopback` / `203.0.113` scan across `autenticacion/`**:
   - Output: `autenticacion/tests.py:4012: ('203.0.113.5', '203.0.113.5'),` (only occurrence; zero `is_private`/`is_loopback` references remain).

7. **Django runtime availability check**:
   - `python3 manage.py check` → `ModuleNotFoundError: No module named 'django'` (expected in host sandbox).

### 1.2 Direct File Inspections (`M6a_p1_backend_ops` I1 + I2 + I3 Scope)

1. **`autenticacion/throttles.py:10-23, 31-112`**:
   - `_TRUSTED_PROXY_NETWORKS` defines explicit proxy networks (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1/128`, `fc00::/7`, `fe80::/10`).
   - `_parse_ip` unwraps `ipv4_mapped` prior to `_is_trusted_proxy_ip(remote_ip)` at line 76.
   - `CredentialsThrottle.allow_request` (lines 37-41) safely handles both DRF `Request.data` (`isinstance(req_data, dict)`) and Django `WSGIRequest.POST` (`AdminLoginThrottle` on `POST /admin/login/` at `amazoniaviva/urls.py:24-27`), leaving `GET /admin/login/` (Docker `HEALTHCHECK`) unthrottled.

2. **`autenticacion/tests.py:3641-4175`**:
   - `test_credentials_throttle_trusted_proxy_ip_extraction` (lines 4000-4051) tests `172.18.0.10`, `'8.8.8.8'`, `'::ffff:8.8.8.8'`, `'203.0.113.5'`, malformed left/right XFF, `'::1'` IPv6 normalization, `TRUSTED_PROXY_COUNT` `0`/`-1`/`2`.
   - `DetalleFeedbackHardeningTests` (lines 3641-3716), `UploadZipAndExcelValidationTests` (lines 3721-3959), `test_admin_login_post_throttled_while_get_unthrottled` (lines 4053-4058), `test_refresh_token_throttled` (lines 4060-4065), `test_non_dict_and_carry_forward_validations` (lines 4067-4125), `test_anular_salida_skips_unpaid_legacy_rows` (lines 4127-4154), and `DeploySecuritySettingsTests` (lines 4157-4175) align cleanly with backend views/serializers/throttles.

3. **Ops / CI / Docs / Backend / Migrations**:
   - `frontend_project/Dockerfile:1-53`: `npm ci`, 11 `VITE_*` `ARG`/`ENV`s, `sed` replaces `/var/run/nginx.pid` before `/run/nginx.pid` at line 40, `USER nginx`, `HEALTHCHECK` on `/healthz`.
   - `frontend_project/nginx.conf:1-116`: strict CSP (`connect-src 'self' https://api.adsoproject.dev ...`), `/healthz`, dotfile block, and all 6 `location` blocks with `add_header` replicate all 6 server security headers.
   - `.github/workflows/deploy.yml:1-202`: `main`-only triggers & branch guards, all 9 `uses:` pinned to 40-char SHAs, PostgreSQL 16 service tests + `check --deploy --tag security --fail-level WARNING` + `npm ci && npm run build`, atomic `pg_dump -Fc -Z 6`, `migrate --noinput`, `staticfiles.json` check, and 5 idempotent seed commands (verified `seed_categorias_productos.py` uses `update_or_create` + `sequence_reset_sql`).
   - `documentacion/despliegue-y-operacion.md:1-157`: documents `git rm --cached` hygiene, proxy headers, `VITE_API_URL` `connect-src`/`.env` sync (line 45), `DOCKER_USERNAME` == `patrick190` (line 46), backup restore drill, Wompi Sandbox E2E gate, and rollback.
   - `autenticacion/views.py`, `views_productos.py`, `vistas_experiencias.py`, `uploads.py`, `compras.py`, `operaciones_pedidos.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/migrations/0023_detalles_venta_entregado_en.py` (matching `autenticacion/models.py:550`): all verified consistent with `M6a` contracts and `ORIGINAL_REQUEST.md`.

---

## Findings

No Critical or Major findings remain.

### [Minor / Informational] Note 1 — Documentation phrasing in `documentacion/seguridad-implementada.md:32`
- **What**: `documentacion/seguridad-implementada.md:32` still describes `CredentialsThrottle` XFF extraction as `"cuando REMOTE_ADDR es privado o loopback"`, whereas `autenticacion/throttles.py:10-23` now narrows trusted proxies to explicit private/loopback/link-local/ULA proxy CIDRs (`_TRUSTED_PROXY_NETWORKS`), excluding documentation (`203.0.113.0/24`, `2001:db8::/32`) and other special-purpose non-proxy ranges.
- **Where**: `documentacion/seguridad-implementada.md:32`
- **Impact**: Non-blocking; can be updated during `M7_validation_certification` if desired, or accepted as high-level prose.

### Verified Claims (`worker_m6a_i3`)
- `git rev-parse main` == `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` → **PASS**
- `git branch --show-current` == `docs/mej-005-pagos` → **PASS**
- `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` → **PASS**
- `python3 -m unittest discover -s tests -v` → `Ran 22 tests — OK` → **PASS**
- Python AST parse across 80 non-scratch `.py` files → `AST_OK: 80` → **PASS**
- `_TRUSTED_PROXY_NETWORKS` / `_is_trusted_proxy_ip` / `get_ident` + subclass inheritance across 31 adversarial edge cases → **PASS**
- `autenticacion/tests.py:4009-4015` alignment with `autenticacion/throttles.py` → **PASS**
- Exclusive file ownership (`autenticacion/throttles.py`, `autenticacion/tests.py`) → **PASS**

---

## Adversarial Challenge Report

**Overall risk assessment**: **LOW** (all host-testable static, logic, YAML, Nginx, and edge-case checks pass; live Django/PostgreSQL/Docker execution remains for `M7_validation_certification`).

| # | Severity | Assumption Challenged | Attack / Failure Scenario | Blast Radius | Mitigation / Result |
|---|---|---|---|---|---|
| 1 | **Low** | IPv4-mapped IPv6 `REMOTE_ADDR` (`::ffff:127.0.0.1`, `::ffff:203.0.113.5`, `::ffff:8.8.8.8`) | `_parse_ip` unwraps `ipv4_mapped` before `_is_trusted_proxy_ip` | Could bypass or misclassify dual-stack Nginx/Docker sockets | **PASS**: `::ffff:127.0.0.1` → trusted (`1.2.3.4`); `::ffff:203.0.113.5` & `::ffff:8.8.8.8` → untrusted (`203.0.113.5`, `8.8.8.8`) |
| 2 | **Low** | Python 3.12+ `is_private` special/doc/CGNAT ranges (`203.0.113.5`, `100.64.0.1`, `2001:db8::1`) | Attacker spoofs `X-Forwarded-For` from non-proxy special ranges | Rate-limit bypass if `is_private` were used | **PASS**: `_is_trusted_proxy_ip` returns `False` for all 3; XFF ignored |
| 3 | **Low** | Mixed IPv4/IPv6 network membership (`IPv4Address in IPv6Network`) | `any(ip in net for net in _TRUSTED_PROXY_NETWORKS)` could raise `TypeError` | `500` on every throttled auth endpoint | **PASS**: Python `ipaddress._BaseNetwork.__contains__` returns `False` on version mismatch; verified across 31 cases |
| 4 | **Low** | Proxy networks (`172.18.0.10`, `fc00::1`, `fe80::1`) & RFC 1918 bounds (`172.15.255.255`, `172.32.0.1`) | Docker/VPN/local proxy vs adjacent public ranges | Legitimate proxy IPs not extracted or public `172.15/172.32` trusted | **PASS**: `172.18.0.10`, `fc00::1`, `fe80::1` → trusted; `172.15.255.255`, `172.32.0.1` → untrusted |
| 5 | **Low** | `AdminLoginThrottle` on Django `WSGIRequest` (no `.data` attribute) & `TokenRefreshThrottle` inheritance | `allow_request` accessing `.data` on `/admin/login/` or subclass overriding `get_ident` | `500` on `/admin/login/` or XFF bypass on refresh | **PASS**: `allow_request` checks `hasattr(request, 'data')` and falls back to `POST['username']`; all 4 subclasses inherit `get_ident` cleanly |

---

## 2. Logic Chain

1. From Observation 1.1(5) and 1.2(1)–(2), replacing `(remote_ip.is_private or remote_ip.is_loopback)` with explicit `_TRUSTED_PROXY_NETWORKS` CIDRs in `autenticacion/throttles.py:10-23,76` ensures identical classification across Python 3.12 (CI/Docker) and Python 3.14 (host), trusting only RFC 1918, loopback, link-local, and ULA proxy networks while rejecting XFF spoofing from global, CGNAT (`100.64.0.0/10`), and RFC 5737/3849 documentation blocks (`203.0.113.5`, `2001:db8::1`).
2. From Observation 1.1(5)–(6), `autenticacion/tests.py:4009-4015` now tests `'8.8.8.8'`, `'::ffff:8.8.8.8'`, and `'203.0.113.5'` against `CredentialsThrottle.get_ident()`, directly locking in the exact behavior verified across 31 adversarial test cases.
3. From Observations 1.1(1)–(4) and 1.2(3), `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) is untouched, versioning (`5.28.1`), all 22 `tests/` unit tests, 80-file Python AST parse, YAML schemas, SHA-pinned CI workflow, Nginx security header inheritance, Dockerfile `sed` ordering, migrations (`0001..0023`), and backend upload/dict/postventa hardening are verified consistent.

---

## 3. Caveats

1. **Django / DRF / OpenPyXL / Docker / Nginx Absent in Host Sandbox**: As verified in Observation 1.1(7), `django` is not installed on this host, so `manage.py check`, `makemigrations --check --dry-run`, `DEBUG=false manage.py check --deploy --tag security --fail-level WARNING`, `manage.py test autenticacion --noinput`, and container builds cannot execute here and must run in CI / Python 3.12 + PostgreSQL runtime (`M7_validation_certification`).
2. **Host-side Git Index Hygiene**: `db.sqlite3` and 3 `amazoniaviva/__pycache__/*.pyc` files remain in `.git/index` until the host-side `git rm --cached` commands in `documentacion/despliegue-y-operacion.md:13-22` are executed before push.

---

## 4. Conclusion

**Verdict: APPROVE**.

`M6a_p1_backend_ops` (Iterations 1–3) passes independent quality review and adversarial stress-testing across all backend, ops, CI, migration, and documentation deliverables without touching `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Ready for Gate PASS and `M7_validation_certification` runtime verification.

---

## 5. Verification Method

1. **Local checks (executed & passed)**:
   ```bash
   git rev-parse main                                  # 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # Ran 22 tests — OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml')); yaml.safe_load(open('docker-compose.yml'))"
   ```
2. **CI / Docker runtime checks (`M7_validation_certification`, Python 3.12 + PostgreSQL)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - Any failure in `python manage.py test autenticacion --noinput` (specifically `EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction`), `makemigrations --check --dry-run`, or `check --deploy --tag security --fail-level WARNING`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
