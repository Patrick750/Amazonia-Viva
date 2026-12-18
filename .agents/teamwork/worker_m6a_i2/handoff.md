# Hard Handoff Report — `worker_m6a_i2` (`M6a_p1_backend_ops` Iteration 2 Implementation)

- **Type**: Hard Handoff
- **Milestone**: `M6a_p1_backend_ops` (Iteration 2 — Step b Implementation)
- **Timestamp (UTC)**: `2026-12-12T15:28:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 Files Modified (Strictly Within Exclusive Write Ownership)
1. `autenticacion/tests.py`:
   - Line 6: updated import to `from unittest.mock import MagicMock, patch`.
   - Lines 3641–3719 (`DetalleFeedbackHardeningTests`): removed impossible duplicate `ExperienciaCalificacion.objects.create(...)` on the same `det_pas`, updated `test_future_tour_rejected_past_tour_promoted_and_duplicate_rows_safe` to test sequential `POST` updates (`2.00` -> `4.00`, `count() == 1`), and added `test_legacy_duplicate_queryset_cleaned_safely` patching `ExperienciaCalificacion.objects.select_for_update` with `MagicMock` to exercise the `qs.count() > 1` cleanup path safely.
   - Lines 3902–3959 (`UploadZipAndExcelValidationTests.test_carga_masiva_productos_and_paquetes_hardening`): added template `GET /api/pack/carga-masiva/` and `GET /api/productos/carga-masiva/` (`200`), corrupted `.xlsx` (`[Content_Types].xml` + `xl/workbook.xml` `b'<broken'`) `POST` -> `400`, and `2147483648` overflow row rejection (`creados == 0`, `len(errores) == 1`) tests.
   - Lines 4000–4047 (`EndpointValidationAndCarryForwardTests.test_credentials_throttle_trusted_proxy_ip_extraction`): added XFF tests covering `'invalid, 198.51.100.20'`, `'1.2.3.4, invalid'`, IPv6 normalization (`'invalid, 2001:0db8:0000:0000:0000:0000:0000:0001'` -> `'2001:db8::1'`), `TRUSTED_PROXY_COUNT=0`, `TRUSTED_PROXY_COUNT=-1`, and `TRUSTED_PROXY_COUNT=2` (`'invalid, 198.51.100.20, 10.0.0.5'` and `'1.2.3.4, 198.51.100.20, invalid'`).
   - Lines 4073–4099 (`EndpointValidationAndCarryForwardTests.test_non_dict_and_carry_forward_validations`): added `['bad']` `400` tests for `POST /api/createnewpack/`, `PUT /api/updatepack/{pk}/`, `POST /api/productos/`, `PUT /api/productos/{pk}/`, and `POST /api/venta/procesar/` (under `override_settings(CHECKOUT_MODE='demo')`), plus JSON `PUT /api/productos/{pk}/` with `{'imagenes_eliminar': [999999]}` returning `200`.
   - Line 4160 (`DeploySecuritySettingsTests`): replaced `SECRET_KEY='s' * 60` with `SECRET_KEY='test-deploy-secret-key-with-distinct-chars-0123456789-abcdef'`.
2. `autenticacion/throttles.py`:
   - Lines 43–69: added `@staticmethod _parse_ip(raw)` unwrapping `ipv4_mapped` and updated `CredentialsThrottle.get_ident` to normalize `REMOTE_ADDR`, ignore untrusted leftmost XFF hops, and parse only `candidates[-trusted_proxies:]`.
3. `autenticacion/views.py`:
   - Lines 29–32: imported `xml.etree.ElementTree as ET`, `zipfile`, and `InvalidFileException`.
   - Lines 412–454 (`NewPack.post`, `UpdatePack.put`): added `isinstance(request.data, dict)` guards returning `400` and scalar `nombre_val` checks before `nombre__iexact` queries.
   - Lines 762–774 (`CargaMasivaPaquetesAPIView.post`): added `cap_dec > 2147483647` int32 upper bound check.
   - Lines 960–997 (`CargaMasivaPaquetesAPIView.post`): wrapped `openpyxl.load_workbook` + `try ... finally: wb.close()` to re-raise `(Http404, APIException)` and return HTTP `400` on `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)`.
   - Lines 2117–2118 (`ProcesarPagoView.post`): added `if not isinstance(request.data, dict): return Response({'error': 'Formato de solicitud inválido.'}, status=status.HTTP_400_BAD_REQUEST)`.
4. `autenticacion/views_productos.py`:
   - Lines 22–25: imported `xml.etree.ElementTree as ET`, `zipfile`, and `InvalidFileException`.
   - Lines 61–67 (`ProductosAPIView.post`) & lines 98–103 (`ProductoDetalleAPIView.put`): added `isinstance(request.data, dict)` guards returning `400` and `request.data.getlist(key) if hasattr(request.data, 'getlist') else request.data.get(key)`.
   - Lines 133–170 (`CargaMasivaProductosAPIView.get`): wrapped workbook generation in `try ... finally: wb.close()` and replaced bare `except:` with `except Exception:`.
   - Lines 238–246 (`CargaMasivaProductosAPIView.post`): added `stock_dec > 2147483647` int32 upper bound check.
   - Lines 338–375 (`CargaMasivaProductosAPIView.post`): wrapped `openpyxl.load_workbook` + `try ... finally: wb.close()` to re-raise `(Http404, APIException)` and return HTTP `400` on `(InvalidFileException, zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, TypeError, EOFError, OSError)`.
5. `autenticacion/compras.py`:
   - Lines 85–87 (`procesar_compra`): added `if not isinstance(data, dict): raise ValidationError({'error': 'Formato de solicitud inválido.'})`.
6. `frontend_project/Dockerfile`:
   - Line 40: swapped `/var/run/nginx.pid` before `/run/nginx.pid` (`&& sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \`).
7. `documentacion/despliegue-y-operacion.md`:
   - Lines 44–46: added operational item 5 documenting (a) updating `connect-src` in `frontend_project/nginx.conf` plus `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` in `.env` when overriding `VITE_API_URL` for staging/custom domains, and (b) matching `secrets.DOCKER_USERNAME` to `patrick190` in `docker-compose.yml`.

### 1.2 Verification Commands Executed (Verbatim Outputs)
1. `git rev-parse main`:
   ```
   8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   ```
   (exit `0`)
2. `git branch --show-current`:
   ```
   docs/mej-005-pagos
   ```
   (exit `0`)
3. `python3 scripts/versionamiento.py check`:
   ```
   Versión consistente: 5.28.1
   ```
   (exit `0`)
4. `python3 -m unittest discover -s tests -v`:
   ```
   test_increment_resets_correct_segments (test_versionamiento.FormatTests.test_increment_resets_correct_segments) ... ok
   test_malformed_or_incoherent_declarations_fail (test_versionamiento.FormatTests.test_malformed_or_incoherent_declarations_fail) ... ok
   test_unversioned_and_bot_subjects_ignored (test_versionamiento.FormatTests.test_unversioned_and_bot_subjects_ignored) ... ok
   test_valid_keywords_and_alias (test_versionamiento.FormatTests.test_valid_keywords_and_alias) ... ok
   test_atomic_push_only_publishes_generated_tags (test_versionamiento.GitIntegrationTests.test_atomic_push_only_publishes_generated_tags) ... ok
   test_batch_order_tags_sync_and_rerun (test_versionamiento.GitIntegrationTests.test_batch_order_tags_sync_and_rerun) ... ok
   test_changelog_records_each_original_author_instead_of_version_bot (test_versionamiento.GitIntegrationTests.test_changelog_records_each_original_author_instead_of_version_bot) ... ok
   test_changelog_records_github_actor_separately_from_git_author (test_versionamiento.GitIntegrationTests.test_changelog_records_github_actor_separately_from_git_author) ... ok
   test_corrupt_version_fails_before_mutation (test_versionamiento.GitIntegrationTests.test_corrupt_version_fails_before_mutation) ... ok
   test_dirty_checkout_and_feature_branch_rejected (test_versionamiento.GitIntegrationTests.test_dirty_checkout_and_feature_branch_rejected) ... ok
   test_existing_tag_never_overwritten (test_versionamiento.GitIntegrationTests.test_existing_tag_never_overwritten) ... ok
   test_initial_push_and_missing_version (test_versionamiento.GitIntegrationTests.test_initial_push_and_missing_version) ... ok
   test_initial_release_starts_at_five_and_patch_is_idempotent (test_versionamiento.GitIntegrationTests.test_initial_release_starts_at_five_and_patch_is_idempotent) ... ok
   test_initial_tag_is_not_created_for_invalid_batch (test_versionamiento.GitIntegrationTests.test_initial_tag_is_not_created_for_invalid_batch) ... ok
   test_invalid_batch_does_not_partially_version (test_versionamiento.GitIntegrationTests.test_invalid_batch_does_not_partially_version) ... ok
   test_local_versioning_does_not_invent_github_user (test_versionamiento.GitIntegrationTests.test_local_versioning_does_not_invent_github_user) ... ok
   test_merge_commit_preserves_individual_versions (test_versionamiento.GitIntegrationTests.test_merge_commit_preserves_individual_versions) ... ok
   test_non_fast_forward_range_fails (test_versionamiento.GitIntegrationTests.test_non_fast_forward_range_fails) ... ok
   test_pr_lint_accepts_divergence_and_excludes_base_only_commits (test_versionamiento.GitIntegrationTests.test_pr_lint_accepts_divergence_and_excludes_base_only_commits) ... ok
   test_pr_lint_rejects_unrelated_histories (test_versionamiento.GitIntegrationTests.test_pr_lint_rejects_unrelated_histories) ... ok
   test_standard_batch_makes_no_commits (test_versionamiento.GitIntegrationTests.test_standard_batch_makes_no_commits) ... ok
   test_subject_is_data_not_shell_code (test_versionamiento.GitIntegrationTests.test_subject_is_data_not_shell_code) ... ok

   ----------------------------------------------------------------------
   Ran 22 tests in 3.663s

   OK
   ```
   (exit `0`)
5. Python AST parse across all non-scratch `.py` files (`python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"`):
   ```
   AST_OK: 80
   ```
   (exit `0`)
6. Package availability probe & `python3 manage.py check` (no `venv` or `.venv` present):
   ```
   /usr/bin/python
   /usr/bin/python3
   django: MISSING (No module named 'django')
   rest_framework: MISSING (No module named 'rest_framework')
   PIL: OK
   openpyxl: MISSING (No module named 'openpyxl')
   yaml: OK
   Traceback (most recent call last):
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 11, in main
       from django.core.management import execute_from_command_line
   ModuleNotFoundError: No module named 'django'

   The above exception was the direct cause of the following exception:

   Traceback (most recent call last):
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 22, in <module>
       main()
       ~~~~^^
     File "/home/patrick/Documentos/Proyectos/Amazonia-Viva/manage.py", line 13, in main
       raise ImportError(
       ...<3 lines>...
       ) from exc
   ImportError: Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?
   ```
7. Additional local sanity checks:
   - `python3 -c "import yaml; d = yaml.safe_load(open('.github/workflows/deploy.yml')); print('DEPLOY_YAML_OK:', list(d.keys()))"` → `DEPLOY_YAML_OK: ['name', True, 'permissions', 'concurrency', 'jobs']` (exit `0`)
   - `grep -n "s|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g" frontend_project/Dockerfile` → `40:    && sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|/run/nginx.pid|/tmp/nginx.pid|g' /etc/nginx/nginx.conf \` (exit `0`)
   - `git diff -- VERSION CHANGELOG.md frontend_project/package.json frontend_project/package-lock.json` → empty (exit `0`)

---

## 2. Logic Chain

1. Removing the duplicate `ExperienciaCalificacion.objects.create` in `DetalleFeedbackHardeningTests` and testing sequential `POST` updates plus a `MagicMock` `select_for_update` chain eliminates the `exp_calificacion_unica_detalle` `IntegrityError` while still verifying both idempotent updates and the legacy duplicate cleanup branch (`vistas_experiencias.py:258-259`).
2. Replacing `SECRET_KEY='s' * 60` in `DeploySecuritySettingsTests` with `'test-deploy-secret-key-with-distinct-chars-0123456789-abcdef'` satisfies Django's `security.W009` (`>= 50` length and `>= 5` distinct characters).
3. Restricting `CredentialsThrottle.get_ident` to parse only `candidates[-trusted_proxies:]` via `_parse_ip` (unwrapping `ipv4_mapped`) prevents attacker-supplied malformed leftmost `X-Forwarded-For` hops from triggering fallback to the shared proxy `REMOTE_ADDR`, while still rejecting malformed trusted rightmost hops.
4. Adding `isinstance(..., dict)` guards (and scalar `nombre` / `getlist` vs dict `.get()` handling) across `NewPack`, `UpdatePack`, `ProcesarPagoView`, `procesar_compra`, `ProductosAPIView`, and `ProductoDetalleAPIView` ensures non-dict JSON payloads return `400` and JSON `dict` payloads with `imagenes_eliminar` succeed cleanly.
5. Wrapping `CargaMasivaProductosAPIView.get` in `try ... finally: wb.close()`, enforcing `<= 2147483647` int32 bounds on `stock`/`capacidad`, and catching malformed OOXML XML/ZIP parsing errors as `400` in both bulk upload `post()` views eliminates resource leaks and 500 crashes on malformed uploads.
6. Reordering `/var/run/nginx.pid` before `/run/nginx.pid` in `frontend_project/Dockerfile:40` prevents partial suffix replacement, and documenting `VITE_API_URL` ↔ `nginx.conf` `connect-src` parity plus `DOCKER_USERNAME == patrick190` in `documentacion/despliegue-y-operacion.md` resolves the remaining Ops/Doc caveats without weakening production CSP.

---

## 3. Caveats

- **Django / DRF / OpenPyXL Absent in Host Sandbox**: `django`, `rest_framework`, and `openpyxl` are not installed in `/usr/bin/python3` (no `venv`/`.venv` in repo), so `manage.py check`, `makemigrations --check --dry-run`, `check --deploy`, and `manage.py test autenticacion --noinput` could not execute locally and remain to be verified in CI / Docker with PostgreSQL and `requirements.txt` installed.

---

## 4. Conclusion

All Iteration 2 fixes across `explorer_m6a_i2_1`, `explorer_m6a_i2_2`, and `explorer_m6a_i2_3` have been implemented strictly within exclusive write ownership on branch `docs/mej-005-pagos`, leaving `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `VERSION`, `CHANGELOG.md`, `package*.json`, `README.md`, `frontend_project/nginx.conf`, `frontend_project/src/**`, `CatalogoTours`, and `CatalogoProductos` untouched. All locally runnable static, versioning, YAML, and unittest checks pass.

---

## 5. Verification Method

1. **Local checks (already verified green)**:
   ```bash
   git rev-parse main                                  # expect: 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   git branch --show-current                           # expect: docs/mej-005-pagos
   python3 scripts/versionamiento.py check             # expect: Versión consistente: 5.28.1
   python3 -m unittest discover -s tests -v            # expect: Ran 22 tests ... OK
   python3 -B -c "import ast, pathlib; files = sorted(p for p in pathlib.Path('.').rglob('*.py') if not any(x in p.parts for x in ('.git','.agents','venv','.venv','scratch')) and 'temp_views_' not in p.name); [ast.parse(p.read_text(encoding='utf-8'), filename=str(p)) for p in files]; print(f'AST_OK: {len(files)}')"
   ```
2. **CI / Docker runtime checks (with Django, DRF, OpenPyXL, Pillow, and PostgreSQL)**:
   ```bash
   python manage.py check
   python manage.py makemigrations --check --dry-run
   DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
   DEBUG=false python manage.py test autenticacion --noinput
   ```
3. **Invalidation Conditions**:
   - Any failure in `DetalleFeedbackHardeningTests`, `UploadZipAndExcelValidationTests`, `EndpointValidationAndCarryForwardTests`, or `DeploySecuritySettingsTests`.
   - `git rev-parse main` != `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
