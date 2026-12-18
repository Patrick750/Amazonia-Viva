# Hard Handoff Report — `worker_m7` (`M7_validation_certification`, Iteration 1, Step b)

- **Type**: Hard Handoff
- **Milestone**: `M7_validation_certification` (Iteration 1, Step b — Certification Report & Final Doc Sync)
- **Timestamp (UTC)**: `2026-12-12T15:56:00Z`
- **Active Branch**: `docs/mej-005-pagos`
- **Protected Branch (`main`)**: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (verified untouched)

---

## 1. Observation

### 1.1 File Modifications & Exclusive Ownership Compliance
1. **`/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/seguridad-implementada.md`**:
   - Verified `autenticacion/throttles.py:10-23,76` (`_TRUSTED_PROXY_NETWORKS` covers loopback `127.0.0.0/8`, `::1/128`, RFC 1918/ULA `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`, and link-local `169.254.0.0/16`, `fe80::/10`) and `autenticacion/views.py:135,175,242,266,290,355,2081` (`CredentialsThrottle` on `VerificarEmail`, `Login`, `ConfirmarPasswordView`; `AuthEmailThrottle` on `ConfirmarVerificacionEmailView`, `ReenviarVerificacionEmailView`, `SolicitarRecuperacionPasswordView`, `ConfirmarRecuperacionPasswordView`).
   - Updated line `32` to document `_TRUSTED_PROXY_NETWORKS` (including link-local ranges) and distinguish `CredentialsThrottle` endpoints from `AuthEmailThrottle` endpoints.
   - Updated line `104` to add a cross-reference to `[certificacion-produccion.md](certificacion-produccion.md)`.
2. **`/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`** (created):
   - Version & Release Status Header: `v5.28.1`, `docs/mej-005-pagos`, `main` intact (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `CHECKOUT_MODE=disabled` / `ALLOW_WITHDRAWALS=false`, explicit verdict: **LISTO EN CÓDIGO PARA PR / STAGING — BLOQUEADO PARA TRÁFICO REAL / ACTIVACIÓN DE PAGOS Y RETIROS HASTA COMPLETAR LAS 4 COMPUERTAS EXTERNAS**.
   - Full `AC1`–`AC9` and `P0-01`..`P0-12` / `P1-01`..`P1-10` traceability matrix mapped to exact files, migrations `0001`–`0023`, and test classes in `autenticacion/tests.py` (directly verified via AST: 22 classes, 194 test methods, including `TimezoneBogotaTests` at line `2159`), plus the exact **19 `.git/index` entries** still pending host `git rm --cached` + `git add -u`.
   - Executed vs Deferred Validations section (with exact deferred CI/staging/Docker commands).
   - Mandatory 4-Gate Pre-Activation Checklist (`Compuerta 1` Git cleanup + external rotation/purge; `Compuerta 2` CI/Staging `deploy.yml` `verify` + TLS/SMTP/RNT/`auditar_operaciones`; `Compuerta 3` 5-scenario Wompi Sandbox E2E; `Compuerta 4` `pg_dump` + isolated `pg_restore` into `amazonia_restore_drill`).
   - Controlled Activation & Rollback Sequence (`.env` progression and reference to `documentacion/despliegue-y-operacion.md`).
3. **`/home/patrick/Documentos/Proyectos/Amazonia-Viva/README.md`**:
   - Added bullet at line `90` under `## Seguridad y operación` linking `[certificacion-produccion.md](documentacion/certificacion-produccion.md)`.
4. **No source code, tests, migrations, Docker/Nginx/CI files, `VERSION`, `CHANGELOG.md`, `package.json`, or `package-lock.json` were modified by `worker_m7`.**

### 1.2 Post-Edit Verbatim Host Validation Outputs (Executed AFTER Final Edit)
1. **Git State (`git rev-parse main && git branch --show-current`)** (exit `0`):
   ```text
   8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
   docs/mej-005-pagos
   ```
2. **Documentation Working Tree Status (`git status --short documentacion README.md`)** (exit `0`):
   ```text
    M README.md
    M documentacion/instructivo-versionamiento.md
    M documentacion/seguridad-implementada.md
   ?? documentacion/certificacion-produccion.md
   ?? documentacion/despliegue-y-operacion.md
   ?? documentacion/rotacion-y-purga-secretos.md
   ```
3. **Version Consistency (`python3 scripts/versionamiento.py check`)** (exit `0`):
   ```text
   Versión consistente: 5.28.1
   ```
4. **Versioning Unit Tests (`python3 -m unittest discover -s tests -v`)** (exit `0`):
   ```text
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
   Ran 22 tests in 2.947s

   OK
   ```
5. **Python AST, YAML, `autenticacion/tests.py` Inventory, Vue SFC/Imports & Static Links** (exit `0`):
   ```text
   PYTHON_AST: checked=80 errors=0
   YAML_PARSE: checked=4 errors=0
   TESTS_PY_INVENTORY: classes=22 test_methods=194
   VUE_SFC: vue_files=67 js_files=25 sfc_issues=6 import_errors=0
   STATIC_LINKS: total=80 unmatched=0
   ```
   *(Note: the 6 `sfc_issues` are valid Vue 3 template-only SFCs without `<script>`: `WelcomeItem.vue` and `components/icons/Icon*.vue`; `STATIC_LINKS` checks `to=`, `router.push(`, and `path:` across all `*.vue` and `*.js` files in `frontend_project/src/` excluding `router/index.js` route definitions; matching only `to=|router\.push\(` gives `68` links with `0` unmatched.)*
6. **Django Check (`python3 manage.py check`)** (exit `1` without `|| true`, host lacks `django`):
   ```text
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
7. **Legacy Tracked Index Entries (`git ls-files db.sqlite3 create_test_users.py create_test_products.py update_test_products.py enrich_extra_attributes.py temp_views_0891f6b.py scratch autenticacion/management/commands/reservar_hoy.py 'amazoniaviva/__pycache__/*.pyc'`)** (19 entries):
   ```text
   amazoniaviva/__pycache__/__init__.cpython-312.pyc
   amazoniaviva/__pycache__/urls.cpython-312.pyc
   amazoniaviva/__pycache__/wsgi.cpython-312.pyc
   autenticacion/management/commands/reservar_hoy.py
   create_test_products.py
   create_test_users.py
   db.sqlite3
   enrich_extra_attributes.py
   scratch/extract_changelog.py
   scratch/refactor_views.py
   scratch/test_axios.js
   scratch/test_upload.py
   scratch/test_zip.py
   scratch/ux-form-audit/before-desktop.png
   scratch/ux-form-audit/before-mobile.png
   scratch/ux-form-audit/before-report.json
   scratch/ux-form-audit/before-tablet.png
   temp_views_0891f6b.py
   update_test_products.py
   ```

---

## 2. Logic Chain
1. Directly inspecting `autenticacion/throttles.py:10-23,76` and `autenticacion/views.py:135,175,242,266,290,355,2081` established the exact `_TRUSTED_PROXY_NETWORKS` CIDR set (loopback, RFC 1918/ULA, link-local) and endpoint split between `CredentialsThrottle` and `AuthEmailThrottle`, allowing precise synchronization at `documentacion/seguridad-implementada.md:32` plus cross-reference at line `104`.
2. Combining verified observations from `explorer_m7_1..3/handoff.md` with direct AST verification of `autenticacion/tests.py` (`22` classes, `194` methods) and `git ls-files` (`19` entries) ensured `documentacion/certificacion-produccion.md` traces every criterion (`AC1`–`AC9`) and diagnostic finding (`P0-01`..`P0-12`, `P1-01`..`P1-10`) accurately and explicitly blocks activation (`CHECKOUT_MODE=disabled`, `ALLOW_WITHDRAWALS=false`) until the 4 external gates pass.
3. Linking `documentacion/certificacion-produccion.md` under `## Seguridad y operación` in `README.md:90` integrates the certification report into the main documentation index without affecting `VERSION` consistency.
4. Re-running all runnable host validations after the final edit confirmed `main` remains untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, `versionamiento.py check` passes (`5.28.1`), all `22` unit tests pass (`2.947s`), and all static Python/YAML/Vue checks report `0` errors.

---

## 3. Caveats
- **Absent Host Runtimes**: `django`, `node`, `npm`, `docker`, `psql`, and `nginx` are not installed on this host, so runtime validation (`manage.py check`, `makemigrations --check --dry-run`, `check --deploy --tag security --fail-level WARNING`, `test autenticacion`, `npm ci && npm run build`, `docker compose`, `nginx -t`) remains deferred to CI/staging (`Compuerta 2`).
- **Read-Only `.git` Sandbox**: The 19 legacy paths remain in `.git/index` until host cleanup (`git rm --cached` + `git add -u`) under `Compuerta 1`.

---

## 4. Conclusion
Milestone `M7_validation_certification` documentation deliverables are complete on `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`):
- `documentacion/seguridad-implementada.md` synced at lines `32` and `104`.
- `documentacion/certificacion-produccion.md` created with the release verdict, full `AC1`–`AC9` & `P0`/`P1` matrix, executed vs deferred validation record, mandatory 4-gate pre-activation checklist, and controlled activation/rollback sequence.
- `README.md` updated at line `90` under `## Seguridad y operación`.
- All post-edit locally runnable checks pass; production payment/withdrawal activation remains gated behind `Compuertas 1–4`.

---

## 5. Verification Method
Run from `/home/patrick/Documentos/Proyectos/Amazonia-Viva`:
1. `git rev-parse main` -> must equal `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.
2. `git branch --show-current` -> must equal `docs/mej-005-pagos`.
3. `python3 scripts/versionamiento.py check` -> must output `Versión consistente: 5.28.1`.
4. `python3 -m unittest discover -s tests -v` -> must output `Ran 22 tests` and `OK`.
5. Inspect `documentacion/seguridad-implementada.md` (lines `32`, `104`), `documentacion/certificacion-produccion.md`, and `README.md` (line `90`).
6. Invalidation conditions: any change to `main` SHA, any mismatch in `versionamiento.py check`, or any unexecuted/failing deferred CI/staging gate before enabling `CHECKOUT_MODE=pending` or `ALLOW_WITHDRAWALS=true`.
