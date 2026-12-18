# Hard Handoff Report — `explorer_m6a_i2_3` (`M6a_p1_backend_ops` Iteration 2: Bulk Upload Cleanup/Edge Cases, Ops/Dockerfile/CSP Polish & Ownership Integrity)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2 — Step a Exploration)
- **Timestamp (UTC)**: `2026-12-12T15:25:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched)
- **Repository Mutated**: No (read-only exploration; only `.agents/teamwork/explorer_m6a_i2_3/*` written)

---

## Summary

`CargaMasivaProductosAPIView.get()` (`autenticacion/views_productos.py:128-162`) creates `openpyxl.Workbook()` without `try ... finally: wb.close()`, whereas `CargaMasivaProductosAPIView.post()` and `CargaMasivaPaquetesAPIView.post()` already handle `wb.close()` and `ZipFile` cleanup properly—though both `.post()` handlers share two 500-vs-400 validation edge cases (corrupted `.xlsx` XML errors in `load_workbook`/`iter_rows` and missing `<= 2147483647` int32 bounds on `stock`/`capacidad`). On the Ops side, `frontend_project/Dockerfile:40` has the `sed` `/run/nginx.pid` before `/var/run/nginx.pid` ordering bug, while `frontend_project/nginx.conf` should remain untouched (preserving strict production CSP) with a concise operational note added to `documentacion/despliegue-y-operacion.md` for custom/staging `VITE_API_URL` and `DOCKER_USERNAME`.

---

## 1. Observation

### 1.1 Local Integrity & Verification Commands Executed (Verbatim)
1. `git rev-parse main` → `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (exit `0`)
2. `git branch --show-current` → `docs/mej-005-pagos` (exit `0`)
3. `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)
4. `python3 scripts/versionamiento.py check` → `Versión consistente: 5.28.1` (exit `0`)
5. `python3 -m unittest discover -s tests -v` → `Ran 22 tests in 6.022s` / `OK` (exit `0`)
6. AST parse across all 80 non-scratch `.py` files → `AST_OK: 80` (exit `0`)
7. `VERSION` (`VERSION:1`) → `5.28.1`; `README.md:3` → `Versión: **5.28.1**`.

### 1.2 Bulk Upload Handle Cleanup & Validation Edge Cases (`views_productos.py`, `views.py`, `uploads.py`, `models.py`)

1. **`CargaMasivaProductosAPIView.get()` (`autenticacion/views_productos.py:126-162`)**:
   ```python
   126:     def get(self, request):
   127:         # Generar plantilla Excel
   128:         wb = openpyxl.Workbook()
   129:         ws = wb.active
   ...
   154:                 except:
   155:                     pass
   ...
   159:         response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
   160:         response['Content-Disposition'] = 'attachment; filename="plantilla_productos.xlsx"'
   161:         wb.save(response)
   162:         return response
   ```
   - No `try ... finally: wb.close()` wrapper (unlike `CargaMasivaPaquetesAPIView.get()` in `autenticacion/views.py:597-637`), plus bare `except:` on line `154` (vs `except Exception:` at `views.py:628`).

2. **Handle cleanup in `CargaMasivaProductosAPIView.post()` (`views_productos.py:164-368`) & `CargaMasivaPaquetesAPIView.post()` (`views.py:639-1001`)**:
   - `autenticacion/uploads.py:108-149` (`validar_xlsx_zip_seguro`): opens `with zipfile.ZipFile(archivo, 'r') as zf:` and `with zf.open(info, 'r') as entrada:`, resetting `archivo.seek(0)` inside `finally:`.
   - `autenticacion/views_productos.py:321-351` & `autenticacion/views.py:945-975`: both call `validar_xlsx_zip_seguro(archivo)`, then `wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)` followed immediately by `try: ... finally: wb.close()`. Early returns inside `try:` (missing sheet, empty header, `> MAX_BULK_COLS`, `> MAX_BULK_ROWS`) still trigger `wb.close()`.

3. **Validation edge case A — Malformed `.xlsx` XML escaping to HTTP 500**:
   - `autenticacion/views_productos.py:321-351, 365-368` and `autenticacion/views.py:945-975, 998-1001`:
     `validar_xlsx_zip_seguro(archivo)` only verifies ZIP integrity, entry counts/paths/uncompressed size, and the presence of `'[Content_Types].xml'` and `'xl/workbook.xml'`. It does **not** parse OOXML XML payloads.
   - If a malformed `.xlsx` contains valid ZIP framing and those two dummy entries, `openpyxl.load_workbook(archivo, read_only=True, data_only=True)` (`views_productos.py:322`, `views.py:946`) or lazy `ws.iter_rows(values_only=True)` (`views_productos.py:327-349`, `views.py:951-973`) can raise `openpyxl.utils.exceptions.InvalidFileException`, `xml.etree.ElementTree.ParseError`, `zipfile.BadZipFile`, `KeyError`, `ValueError`, `TypeError`, `EOFError`, or `OSError`.
   - Those exceptions bypass `except (Http404, APIException): raise` and fall into the outer `except Exception:` (`views_productos.py:367-368`, `views.py:1000-1001`), returning **HTTP 500** (`{'error': 'Error al procesar el archivo.'}`) instead of **HTTP 400**.

4. **Validation edge case B — PostgreSQL 32-bit integer overflow (`> 2147483647`) on `stock` and `capacidad`**:
   - `autenticacion/models.py:418`: `Productos.stock = models.IntegerField(null=False, blank=False)` (PostgreSQL `integer`, max `2147483647`).
   - `autenticacion/models.py:281`: `PaqueteTuristico.capacidad = models.PositiveIntegerField(verbose_name="Capacidad Máxima")` (PostgreSQL `integer`, max `2147483647`).
   - `autenticacion/views_productos.py:226-229` validates `stock_dec` as finite, integral, `>= 0`, **without** checking `stock_dec > 2147483647` (even though `cat_id` at line `256` checks `if cat_id > 2147483647: raise ValueError`).
   - `autenticacion/views.py:754-757` validates `cap_dec` as finite, integral, `>= 1`, **without** checking `cap_dec > 2147483647` (even though `cat_id` at line `800` checks `if cat_id > 2147483647: raise ValueError`).
   - A single row with `stock=9999999999` or `capacidad=9999999999` passes row validation and crashes `bulk_create` / `bulk_update` (`views_productos.py:357`, `views.py:981, 983`) with PostgreSQL `DataError` (`500`).

### 1.3 Ops, Dockerfile, Nginx CSP & Documentation (`reviewer_m6a_2` Minor Findings 1–3)

1. **Minor Finding 1 — `frontend_project/Dockerfile:40`**:
   ```dockerfile
   39:     && sed -i '/^user /d' /etc/nginx/nginx.conf \
   40:     && sed -i 's|/run/nginx.pid|/tmp/nginx.pid|g; s|/var/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \
   ```
   - `/var/run/nginx.pid` contains `/run/nginx.pid` as a suffix; executing `s|/run/nginx.pid|/tmp/nginx.pid|g` first turns `/var/run/nginx.pid` into `/var/tmp/nginx.pid`.

2. **Minor Finding 2 — `frontend_project/nginx.conf` CSP `connect-src` (`32, 51, 62, 73, 84, 95, 106`) vs `VITE_API_URL`**:
   - `frontend_project/nginx.conf:32` (and repeated at `51, 62, 73, 84, 95, 106`):
     `connect-src 'self' https://api.adsoproject.dev https://nominatim.openstreetmap.org https://tile.openstreetmap.org https://*.tile.openstreetmap.org;`
   - `frontend_project/Dockerfile:8`: `ARG VITE_API_URL=https://api.adsoproject.dev/`
   - `.github/workflows/deploy.yml:138`: `VITE_API_URL=${{ vars.VITE_API_URL || 'https://api.adsoproject.dev/' }}`
   - `frontend_project/src/api/axios.js:3`: `const baseURL = import.meta.env.VITE_API_URL || 'https://api.adsoproject.dev/';`
   - `documentacion/despliegue-y-operacion.md:31, 96-102` covers `https://api.adsoproject.dev` and `VITE_*` variables, but does not note that overriding `VITE_API_URL` for staging/custom domains also requires updating `connect-src` in `frontend_project/nginx.conf`.

3. **Minor Finding 3 (`reviewer_m6a_2/handoff.md:94-97`)**:
   - Pre-existing `.git/index` entries (`db.sqlite3`, `amazoniaviva/__pycache__/*.pyc`, deleted test scripts, `scratch/`): already documented at `documentacion/despliegue-y-operacion.md:11-22` and `documentacion/seguridad-implementada.md:9` (`M7` host pre-commit step).
   - Sibling workflows `.github/workflows/version-on-merge.yml` and `.github/workflows/pr-lint.yml`: verified unmodified by `M6a` (`@v4`/`@v5` tags; outside `deploy.yml` scope).
   - `docker-compose.yml:8,36,74` hardcodes `patrick190/amazoniaviva_*`: `docker-compose.yml` is outside `M6a` ownership (`PROJECT.md:49`), and `.github/workflows/deploy.yml:128-129,150-151` uses `${{ secrets.DOCKER_USERNAME }}/amazoniaviva_*`. `documentacion/despliegue-y-operacion.md` does not yet state that `secrets.DOCKER_USERNAME` must match `patrick190` in `docker-compose.yml`.

### 1.4 `M6a` Ownership Integrity
- `CatalogoTours` (`autenticacion/views.py:1004-1128`) and `CatalogoProductos` (`autenticacion/views.py:1193-1276`): verified untouched by `M6a` (changes vs `HEAD` are strictly M3/M5 `estado_pago='Pagado'`, `documentos_verificados_admin`, `tz.localdate()`, `'Reembolso'`/`'Reembolsado'`; response contracts `{count, page, page_size, total_pages, results}` and `list` preserved).
- `README.md:3`: `Versión: **5.28.1**` untouched.
- `VERSION`: `5.28.1` untouched; `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` is empty.
- `main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` untouched; active branch is `docs/mej-005-pagos`.

---

## 2. Logic Chain

1. From Observation 1.2(1), `CargaMasivaProductosAPIView.get()` leaks an unclosed `openpyxl.Workbook` handle until GC and uses bare `except:`. Wrapping lines `129-162` in `try ... finally: wb.close()` (matching `views.py:598-637`) and changing `except:` to `except Exception:` eliminates the discrepancy cleanly.
2. From Observation 1.2(2)–(4), `wb.close()` and `ZipFile` cleanup in both `.post()` handlers are already sound, but malformed OOXML XML after passing `validar_xlsx_zip_seguro` and `stock`/`capacidad > 2147483647` both cause unhandled HTTP 500s. Catching `load_workbook`/`iter_rows` parse failures as HTTP 400 and adding `> 2147483647` guards to `stock`/`capacidad` prevents 500 crashes on adversarial `.xlsx`/CSV inputs.
3. From Observation 1.3(1), swapping `/var/run/nginx.pid` before `/run/nginx.pid` in `frontend_project/Dockerfile:40` makes the `sed` rewrite order-independent across `nginx:alpine` releases without altering runtime behavior.
4. From Observation 1.3(2)–(3), weakening `frontend_project/nginx.conf` CSP (`https:` in `connect-src`) would degrade production security, and templating `nginx.conf` at runtime introduces unnecessary complexity under non-root `USER nginx`. Keeping `frontend_project/nginx.conf` unchanged and documenting `VITE_API_URL` ↔ `nginx.conf` `connect-src` parity (plus `secrets.DOCKER_USERNAME == patrick190`) in `documentacion/despliegue-y-operacion.md` resolves the operational caveat with zero production CSP regression.
5. From Observation 1.4, all `M6a` ownership boundaries and protected references (`main`, `VERSION`, `README.md:3`, `CatalogoTours`, `CatalogoProductos`) remain intact.

---

## 3. Caveats

1. **Absent Host Runtimes**: `django`, `openpyxl`, `PIL`, `yaml`, `docker`, `nginx`, and `node` are not installed in this sandbox, so runtime execution of `CargaMasivaProductosAPIView.get()`, `UploadZipAndExcelValidationTests`, and `docker build` / `nginx -t` could not be executed locally and must run in CI / host verification (`M7`).
2. **Sibling `Workbook()` Exports (Out of Scope / Optional)**: `autenticacion/vistas_liquidacion.py:527-582` (`_exportar_xls`) and `autenticacion/vistas_reportes.py:474-551` (`_exportar_xlsx`) also instantiate `Workbook()` without `try ... finally: wb.close()`. Because they were not part of `M6a` changes (`reviewer_m6a_1` Minor Finding 4 specifically targets `views_productos.py:128-162`), they are noted here as optional/follow-up cleanup rather than mandatory `M6a` changes.
3. **Sibling Workflows & `.git/index`**: `.github/workflows/version-on-merge.yml` and `.github/workflows/pr-lint.yml` are outside `deploy.yml` scope and should remain untouched; `.git/index` untracking (`git rm --cached`) remains a host pre-commit step (`M7`).

---

## 4. Conclusion — Concrete Line-Numbered Remediation Plan for `worker_m6a_i2`

*(Apply alongside the Critical/Major fixes from `explorer_m6a_i2_1` / `explorer_m6a_i2_2` for `autenticacion/tests.py` and `autenticacion/throttles.py`.)*

### 4.1 `autenticacion/views_productos.py`
1. **Lines `128-162` (`CargaMasivaProductosAPIView.get`)** — Add `try ... finally: wb.close()` and replace bare `except:` at line `154`:
   - **Before (`128-162`)**:
     ```python
     wb = openpyxl.Workbook()
     ws = wb.active
     ...
         except:
             pass
     ...
     wb.save(response)
     return response
     ```
   - **After**:
     ```python
     wb = openpyxl.Workbook()
     try:
         ws = wb.active
         ...
             except Exception:
                 pass
         ...
         wb.save(response)
         return response
     finally:
         wb.close()
     ```
2. **Lines `226-229` (`CargaMasivaProductosAPIView.post` — `stock` int32 upper bound)**:
   - **Before (`227-229`)**:
     ```python
     if not stock_dec.is_finite() or stock_dec != stock_dec.to_integral_value() or stock_dec < 0:
         raise ValueError
     stock = int(stock_dec)
     ```
   - **After**:
     ```python
     if (
         not stock_dec.is_finite()
         or stock_dec != stock_dec.to_integral_value()
         or stock_dec < 0
         or stock_dec > 2147483647
     ):
         raise ValueError
     stock = int(stock_dec)
     ```
3. **Lines `320-351` (`CargaMasivaProductosAPIView.post` — corrupted `.xlsx` XML parse -> 400 instead of 500)**:
   - Import `from openpyxl.utils.exceptions import InvalidFileException` and `import zipfile, xml.etree.ElementTree as ET` (or catch `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)` around `load_workbook` + `ws.iter_rows` parsing, re-raising `APIException` / `Http404`).
   - Specifically, wrap lines `322-351` inside:
     ```python
     try:
         wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
         try:
             ...  # existing lines 324-349 (note: procesar_fila already catches row-level exceptions internally)
         finally:
             wb.close()
     except (Http404, APIException):
         raise
     except (InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError):
         return Response(
             {"error": "El archivo Excel está corrupto o no tiene un formato válido."},
             status=status.HTTP_400_BAD_REQUEST,
         )
     ```

### 4.2 `autenticacion/views.py`
1. **Lines `754-757` (`CargaMasivaPaquetesAPIView.post` — `capacidad` int32 upper bound)**:
   - **Before (`755-757`)**:
     ```python
     if not cap_dec.is_finite() or cap_dec != cap_dec.to_integral_value() or cap_dec < 1:
         raise ValueError
     capacidad = int(cap_dec)
     ```
   - **After**:
     ```python
     if (
         not cap_dec.is_finite()
         or cap_dec != cap_dec.to_integral_value()
         or cap_dec < 1
         or cap_dec > 2147483647
     ):
         raise ValueError
     capacidad = int(cap_dec)
     ```
2. **Lines `944-975` (`CargaMasivaPaquetesAPIView.post` — corrupted `.xlsx` XML parse -> 400 instead of 500)**:
   - Wrap `openpyxl.load_workbook(...)` and `try ... finally: wb.close()` (lines `946-975`) with the same `except (Http404, APIException): raise` + `except (InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError): return Response({"error": "El archivo Excel está corrupto o no tiene un formato válido."}, status=status.HTTP_400_BAD_REQUEST)`.

### 4.3 `autenticacion/tests.py` (`UploadZipAndExcelValidationTests`)
- **Lines `3775-3858` (`test_carga_masiva_productos_and_paquetes_hardening`)**:
  Add focused assertions verifying:
  1. `GET /api/productos/carga-masiva/` and `GET /api/pack/carga-masiva/` return `200` with valid `.xlsx` content type.
  2. A malformed `.xlsx` ZIP containing valid `[Content_Types].xml` + corrupted `xl/workbook.xml` (`b'<broken'`) returns `400` (not `500`) on `/api/productos/carga-masiva/` and `/api/pack/carga-masiva/`.
  3. Rows with `stock = 2147483648` (products) or `capacidad = 2147483648` (packages) are rejected cleanly in `errores` (`creados == 0`, `200`) instead of crashing `bulk_create` with `500`.

### 4.4 `frontend_project/Dockerfile`
- **Line `40`**: Swap `/var/run/nginx.pid` before `/run/nginx.pid`:
  - **Before (`40`)**:
    ```dockerfile
        && sed -i 's|/run/nginx.pid|/tmp/nginx.pid|g; s|/var/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \
    ```
  - **After**:
    ```dockerfile
        && sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \
    ```

### 4.5 `frontend_project/nginx.conf` (Keep As-Is)
- **No changes** to `frontend_project/nginx.conf`. Keep `connect-src 'self' https://api.adsoproject.dev ...` strict for production.

### 4.6 `documentacion/despliegue-y-operacion.md`
- **Section 2 (after line `31`) or Section 5 (after line `96`)**: Add a short operational note:
  - State that `frontend_project/nginx.conf` restricts CSP `connect-src` to `https://api.adsoproject.dev` in production; if a staging or custom environment overrides `VITE_API_URL` (GitHub `vars.VITE_API_URL` or `--build-arg VITE_API_URL`), that origin must also be added to `connect-src` in `frontend_project/nginx.conf` and to `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` in `.env`.
  - Note in Section 2/5 or Section 3 that `.github/workflows/deploy.yml` expects `secrets.DOCKER_USERNAME` to match the `patrick190` namespace used in `docker-compose.yml` (`patrick190/amazoniaviva_backend`, `patrick190/amazoniaviva_frontend`).

---

## 5. Verification Method

1. **Local Static & Integrity Checks (in workspace)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json  # expect: empty
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests — OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   grep -n "s|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g" frontend_project/Dockerfile
   ```
2. **CI / Docker Runtime Verification (when runtimes are available)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   docker build -f frontend_project/Dockerfile --build-arg VITE_API_URL=https://api.adsoproject.dev/ -t amazonia-frontend-test frontend_project
   docker run --rm --entrypoint nginx amazonia-frontend-test -t
   ```
3. **Invalidation Conditions**:
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, or `VERSION` / `README.md:3` modified.
   - `CatalogoTours` or `CatalogoProductos` response contracts altered.
   - Any failure in `UploadZipAndExcelValidationTests` (template `GET`, corrupted `.xlsx` 400, int32 `stock`/`capacidad` rejection) or `frontend_project/Dockerfile` build / `nginx -t`.
