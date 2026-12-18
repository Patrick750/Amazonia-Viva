# Hard Handoff Report — `explorer_m6a_i3_1` (`M6a_p1_backend_ops` Iteration 3 Investigation & Remediation Plan)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 3, Step a — Read-Only Investigation & Synthesis)
- **Timestamp (UTC)**: `2026-12-12T15:32:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

## Core Summary

`EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction` (`autenticacion/tests.py:4009-4010`) fails deterministically in Python 3.12+ (`.github/workflows/deploy.yml:89`, `amazoniaviva/Dockerfile:1`) and Python 3.14 because RFC 5737 `203.0.113.0/24` (`TEST-NET-3`) has `ipaddress.is_private == True` (`is_global == False`), causing `CredentialsThrottle.get_ident` (`autenticacion/throttles.py:61`) to treat `'203.0.113.5'` as a trusted proxy and return `'1.2.3.4'` from `HTTP_X_FORWARDED_FOR`. Recommend **both**: (1) replacing `(remote_ip.is_private or remote_ip.is_loopback)` in `autenticacion/throttles.py:61` with explicit trusted proxy CIDRs (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1/128`, `fc00::/7`, `fe80::/10`) via `_is_trusted_proxy_ip(ip)`, and (2) updating `autenticacion/tests.py:4009-4010` to assert non-trusted `REMOTE_ADDR` behavior for `'8.8.8.8'`, `'::ffff:8.8.8.8'`, and `'203.0.113.5'`.

---

## 1. Observation

### 1.1 Git & Environment Checks (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `python3 --version` → `Python 3.14.10` (exit `0`)
4. Runtime target in CI/Docker:
   - `.github/workflows/deploy.yml:89`: `python-version: '3.12'`
   - `amazoniaviva/Dockerfile:1`: `FROM python:3.12-slim`

### 1.2 Direct Inspection of `autenticacion/throttles.py` and `autenticacion/tests.py`
1. `autenticacion/throttles.py:43-69`:
   ```python
   43:     @staticmethod
   44:     def _parse_ip(raw):
   45:         ip = ipaddress.ip_address(raw)
   46:         if getattr(ip, 'ipv4_mapped', None) is not None:
   47:             ip = ip.ipv4_mapped
   48:         return ip
   49: 
   50:     def get_ident(self, request):
   51:         remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
   52:         if not remote_addr:
   53:             return 'unknown'
   54:         try:
   55:             remote_ip = self._parse_ip(remote_addr)
   56:         except ValueError:
   57:             return remote_addr
   58: 
   59:         trusted_proxies = max(0, int(getattr(settings, 'TRUSTED_PROXY_COUNT', 0) or 0))
   60:         xff = request.META.get('HTTP_X_FORWARDED_FOR')
   61:         if isinstance(xff, str) and xff and trusted_proxies > 0 and (remote_ip.is_private or remote_ip.is_loopback):
   62:             candidates = [part.strip() for part in xff.split(',') if part.strip()]
   63:             if len(candidates) >= trusted_proxies:
   64:                 try:
   65:                     trusted_hops = [str(self._parse_ip(hop)) for hop in candidates[-trusted_proxies:]]
   66:                     return trusted_hops[0]
   67:                 except ValueError:
   68:                     pass
   69:         return str(remote_ip)
   ```
   - Subclasses inheriting `get_ident` (`autenticacion/throttles.py:75-96`): `AuthEmailThrottle`, `RegistroThrottle`, `TokenRefreshThrottle`, `AdminLoginThrottle`.
   - `TRUSTED_PROXY_COUNT` configuration: `.env.example:7` (`TRUSTED_PROXY_COUNT=1`), `amazoniaviva/settings.py:180` (`TRUSTED_PROXY_COUNT = config('TRUSTED_PROXY_COUNT', default=1, cast=int)`).
   - Documentation: `documentacion/seguridad-implementada.md:30,32` documents `TRUSTED_PROXY_COUNT` and describes extracting client IP from the right when `REMOTE_ADDR` is private or loopback.

2. `autenticacion/tests.py:4000-4047`:
   - Lines `4006-4007` (`req_trusted`): `REMOTE_ADDR='172.18.0.10'`, `HTTP_X_FORWARDED_FOR='1.2.3.4, 198.51.100.20'` → expects `'198.51.100.20'`.
   - Lines `4009-4010` (`req_public`):
     ```python
     4009:         req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
     4010:         self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
     ```
   - Lines `4012-4046`: `req_bad_left` (`REMOTE_ADDR='172.18.0.10'`, XFF `'invalid, 198.51.100.20'` → `'198.51.100.20'`), `req_bad_right` (`'172.18.0.10'`), `req_ipv6` (`REMOTE_ADDR='::1'`, XFF `'invalid, 2001:0db8:0000:0000:0000:0000:0000:0001'` → `'2001:db8::1'`), `req_zero` (`TRUSTED_PROXY_COUNT=0` → `'172.18.0.10'`), `req_neg` (`TRUSTED_PROXY_COUNT=-1` → `'172.18.0.10'`), `req_two_ok` (`TRUSTED_PROXY_COUNT=2`, `'invalid, 198.51.100.20, 10.0.0.5'` → `'198.51.100.20'`), `req_two_bad` (`'172.18.0.10'`).

### 1.3 Python 3.12+ vs Python 3.14 `ipaddress` Probe Results

Executed `python3 -c ...` on host (`Python 3.14.10`) and inspected `/usr/lib/python3.14/ipaddress.py` (`IPv4Address.is_private`, `IPv6Address.is_private`, `_IPv4Constants._private_networks`, `_IPv6Constants._private_networks`):

| Address | Range / Purpose | `_parse_ip` Effective | `is_private` | `is_loopback` | `is_global` | Explicit Trusted Proxy CIDR Match |
|---|---|---|---:|---:|---:|---:|
| `203.0.113.5` | RFC 5737 `TEST-NET-3` (`203.0.113.0/24`) | `203.0.113.5` | `True` | `False` | `False` | `False` |
| `198.51.100.20` | RFC 5737 `TEST-NET-2` (`198.51.100.0/24`) | `198.51.100.20` | `True` | `False` | `False` | `False` |
| `192.0.2.1` | RFC 5737 `TEST-NET-1` (`192.0.2.0/24`) | `192.0.2.1` | `True` | `False` | `False` | `False` |
| `2001:db8::1` | RFC 3849 Doc IPv6 (`2001:db8::/32`) | `2001:db8::1` | `True` | `False` | `False` | `False` |
| `100.64.0.1` | RFC 6598 CGNAT (`100.64.0.0/10`) | `100.64.0.1` | `False` | `False` | `False` | `False` |
| `172.18.0.10` | RFC 1918 (`172.16.0.0/12`, Docker bridge) | `172.18.0.10` | `True` | `False` | `False` | `True` |
| `10.0.0.5` | RFC 1918 (`10.0.0.0/8`) | `10.0.0.5` | `True` | `False` | `False` | `True` |
| `127.0.0.1` | Loopback (`127.0.0.0/8`) | `127.0.0.1` | `True` | `True` | `False` | `True` |
| `::1` | IPv6 Loopback (`::1/128`) | `::1` | `True` | `True` | `False` | `True` |
| `fc00::1` / `fd12::1` | RFC 4193 IPv6 ULA (`fc00::/7`) | `fc00::1` / `fd12::1` | `True` | `False` | `False` | `True` |
| `fe80::1` | IPv6 Link-Local (`fe80::/10`) | `fe80::1` | `True` | `False` | `False` | `True` |
| `8.8.8.8` | Global Public IPv4 | `8.8.8.8` | `False` | `False` | `True` | `False` |
| `::ffff:8.8.8.8` | IPv4-mapped IPv6 Public (`8.8.8.8`) | `8.8.8.8` | `False` | `False` | `True` | `False` |

Key stdlib `ipaddress` observations:
1. `_IPv4Constants._private_networks` includes `0.0.0.0/8`, `192.0.0.0/24`, `192.0.2.0/24`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `240.0.0.0/4`, `255.255.255.255/32` in addition to RFC 1918, loopback, and `169.254.0.0/16`.
2. `_IPv6Constants._private_networks` includes `::/128`, `::ffff:0.0.0.0/96`, `64:ff9b:1::/48`, `100::/64`, `2001::/23`, `2001:db8::/32`, `2002::/16`, `3fff::/20` in addition to `::1/128`, `fc00::/7`, and `fe80::/10`.
3. Python 3.12+ vs Python 3.14 alignment: per CPython `ipaddress` specification (`inspect.getsource(ipaddress.IPv6Address.is_private.fget)`), `is_private` means "defined as not globally reachable by IANA special-purpose registries, except `100.64.0.0/10` (`is_private == False`, `is_global == False`)" and delegates `ipv4_mapped` (`::ffff:0:0/96`) to `address.ipv4_mapped.is_private`. Therefore, **both Python 3.12 (CI/Docker) and Python 3.14 (host)** evaluate `is_private == True` for `203.0.113.5`, `198.51.100.20`, `192.0.2.1`, and `2001:db8::1`, and `is_private == False, is_global == True` for `8.8.8.8` and `::ffff:8.8.8.8`. (Python 3.13/3.14 also added newer IANA special blocks such as `3fff::/20` to `_private_networks`, proving `is_private` varies across Python releases.)
4. Simulation of the proposed `_TRUSTED_PROXY_NETWORKS` + `_is_trusted_proxy_ip(ip)` logic across 21 cases (including mixed IPv4/IPv6 membership checks, `::ffff:8.8.8.8`, `::ffff:172.18.0.10`, `203.0.113.5`, `198.51.100.20`, `192.0.2.1`, `2001:db8::1`, `100.64.0.1`, `8.8.8.8`, `fc00::1`, `fe80::1`, and all existing test cases) passed `21/21` with no `TypeError`.

---

## 2. Logic Chain (Synthesis Across `reviewer_m6a_i2_1` and `reviewer_m6a_i2_2`)

### Consensus
- Both `reviewer_m6a_i2_1/handoff.md` (lines 21, 102–108, 134–136) and `reviewer_m6a_i2_2/handoff.md` (lines 19, 77–83, 113–115) independently identified the exact same Critical defect: `autenticacion/tests.py:4009-4010` (`REMOTE_ADDR='203.0.113.5'`) fails deterministically against `autenticacion/throttles.py:61` (`remote_ip.is_private or remote_ip.is_loopback`) in Python 3.12+ and Python 3.14 because `203.0.113.0/24` has `is_private == True`.
- Both reviewers agree all other Iteration 2 fixes (`DetalleFeedbackHardeningTests`, `DeploySecuritySettingsTests`, `UploadZipAndExcelValidationTests`, `views.py`/`views_productos.py`/`compras.py` guards, `frontend_project/Dockerfile:40`, `frontend_project/nginx.conf`, `.github/workflows/deploy.yml`, `documentacion/despliegue-y-operacion.md:44-46`) are sound and within `M6a` boundaries.

### Resolved Conflicts / Design Decision
- Both reviewers marked narrowing `autenticacion/throttles.py:61` to explicit trusted proxy networks as optional alongside fixing `autenticacion/tests.py:4009-4010`.
- **Reasoning for adopting explicit CIDRs in `autenticacion/throttles.py` now**:
  1. `ipaddress.is_private` does not mean "trusted local proxy"; in Python 3.12+ it matches documentation (`TEST-NET-1/2/3`, `2001:db8::/32`), benchmarking (`198.18.0.0/15`), `0.0.0.0/8`, `240.0.0.0/4`, Teredo/6to4/NAT64, and evolves across Python versions (e.g., `3fff::/20` in 3.13/3.14).
  2. Defining `_TRUSTED_PROXY_NETWORKS` explicitly (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1/128`, `fc00::/7`, `fe80::/10`) via `_is_trusted_proxy_ip(ip)` aligns strictly with actual Docker/Nginx/localhost/VPC proxy topologies, eliminates cross-Python version drift between Python 3.12 (CI/Docker) and Python 3.14 (host), and prevents non-routable/documentation ranges from ever trusting spoofed `X-Forwarded-For` headers.
  3. Existing `tests.py:4006-4046` cases (`172.18.0.10` in `172.16.0.0/12`, `::1` in `::1/128`) remain trusted proxies, and `X-Forwarded-For` client hops (`198.51.100.20`, `2001:db8::1`) are parsed via `_parse_ip` without restricting client IP ranges.

### Gaps
- Live Django/DRF/PostgreSQL execution of `python manage.py test autenticacion --noinput` remains unrun in this host sandbox due to absent `django`/`rest_framework`/`openpyxl` packages.

---

## 3. Caveats

1. **Host Python Packages Absent**: `django`, `rest_framework`, and `openpyxl` are not installed in `/usr/bin/python3` on this host, so `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` cannot be executed live locally and require CI / Python 3.12 Docker execution.
2. **Host vs CI Python Version**: Local probes ran on Python `3.14.10` while CI (`.github/workflows/deploy.yml:89`) and production (`amazoniaviva/Dockerfile:1`) use Python `3.12`. Because the proposed `_is_trusted_proxy_ip(ip)` uses explicit `ipaddress.ip_network(...)` CIDRs rather than `is_private`, behavior is invariant across Python 3.12 and 3.14.

---

## 4. Conclusion & Line-Numbered Remediation Plan

Recommend implementing **both** changes below in Iteration 3 (`worker_m6a_i3`):

### Change 1 — `autenticacion/throttles.py` (Explicit Trusted Proxy CIDRs via `_is_trusted_proxy_ip`)

- **Target file**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/throttles.py`
- **Lines 9–13** (add `_TRUSTED_PROXY_NETWORKS` and `_is_trusted_proxy_ip(ip)`):
  - **Before (`autenticacion/throttles.py:8-12`)**:
    ```python
    from .models import IntentosCredenciales


    class CredentialsThrottle(BaseThrottle):
    ```
  - **After**:
    ```python
    from .models import IntentosCredenciales

    _TRUSTED_PROXY_NETWORKS = (
        ipaddress.ip_network('127.0.0.0/8'),
        ipaddress.ip_network('10.0.0.0/8'),
        ipaddress.ip_network('172.16.0.0/12'),
        ipaddress.ip_network('192.168.0.0/16'),
        ipaddress.ip_network('169.254.0.0/16'),
        ipaddress.ip_network('::1/128'),
        ipaddress.ip_network('fc00::/7'),
        ipaddress.ip_network('fe80::/10'),
    )


    def _is_trusted_proxy_ip(ip):
        return any(ip in net for net in _TRUSTED_PROXY_NETWORKS)


    class CredentialsThrottle(BaseThrottle):
    ```
- **Line 61** (replace `remote_ip.is_private or remote_ip.is_loopback` with `_is_trusted_proxy_ip(remote_ip)`):
  - **Before (`autenticacion/throttles.py:61`)**:
    ```python
            if isinstance(xff, str) and xff and trusted_proxies > 0 and (remote_ip.is_private or remote_ip.is_loopback):
    ```
  - **After**:
    ```python
            if isinstance(xff, str) and xff and trusted_proxies > 0 and _is_trusted_proxy_ip(remote_ip):
    ```
  - *Note*: `remote_ip` was already unwrapped via `self._parse_ip(remote_addr)` at line 55 (so `::ffff:8.8.8.8` becomes `8.8.8.8` → `False`, and `::ffff:172.18.0.10` becomes `172.18.0.10` → `True`).

### Change 2 — `autenticacion/tests.py` (Update `test_credentials_throttle_trusted_proxy_ip_extraction`)

- **Target file**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/autenticacion/tests.py`
- **Lines 4009–4011** (replace single `203.0.113.5` public check with `8.8.8.8`, `::ffff:8.8.8.8`, and `203.0.113.5` explicit-CIDR non-proxy regression check):
  - **Before (`autenticacion/tests.py:4009-4010`)**:
    ```python
            req_public = rf.post('/api/login/', REMOTE_ADDR='203.0.113.5', HTTP_X_FORWARDED_FOR='1.2.3.4')
            self.assertEqual(throttle.get_ident(req_public), '203.0.113.5')
    ```
  - **After**:
    ```python
            for public_remote, expected_ident in (
                ('8.8.8.8', '8.8.8.8'),
                ('::ffff:8.8.8.8', '8.8.8.8'),
                ('203.0.113.5', '203.0.113.5'),
            ):
                req_public = rf.post('/api/login/', REMOTE_ADDR=public_remote, HTTP_X_FORWARDED_FOR='1.2.3.4')
                self.assertEqual(throttle.get_ident(req_public), expected_ident)
    ```
  - *Rationale*:
    - `'8.8.8.8'` validates genuinely global IPv4 is not trusted for `X-Forwarded-For`.
    - `'::ffff:8.8.8.8'` validates `_parse_ip` unwrapping + non-trust of global IPv4-mapped IPv6.
    - `'203.0.113.5'` explicitly locks in the regression requirement that RFC 5737 / `ipaddress.is_private` non-routable documentation blocks are **not** treated as trusted proxies under `_is_trusted_proxy_ip`.

### Ownership & Branch Constraints
- Only `autenticacion/throttles.py` and `autenticacion/tests.py` are modified (both within `M6a` ownership).
- Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `VERSION`, `CHANGELOG.md`, `frontend_project/package*.json`, or `frontend_project/src/**`.

---

## 5. Verification Method

After `worker_m6a_i3` applies Changes 1 & 2, verify with:
1. **Local checks (host)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **Standalone `autenticacion/throttles.py` AST + `_is_trusted_proxy_ip` logic check** (without Django):
   - Parse `autenticacion/throttles.py` AST, extract `_TRUSTED_PROXY_NETWORKS` and `_is_trusted_proxy_ip`, and assert `False` for `8.8.8.8`, `203.0.113.5`, `198.51.100.20`, `192.0.2.1`, `2001:db8::1`, `100.64.0.1` and `True` for `127.0.0.1`, `10.0.0.5`, `172.18.0.10`, `192.168.1.10`, `169.254.1.1`, `::1`, `fc00::1`, `fe80::1`.
3. **CI / Docker runtime checks (Python 3.12 + PostgreSQL)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
4. **Invalidation Conditions**:
   - `_is_trusted_proxy_ip` returning `True` for `'203.0.113.5'`, `'8.8.8.8'`, or `'100.64.0.1'`.
   - `test_credentials_throttle_trusted_proxy_ip_extraction` failing on `'8.8.8.8'`, `'::ffff:8.8.8.8'`, `'203.0.113.5'`, `'172.18.0.10'`, or `'::1'`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
