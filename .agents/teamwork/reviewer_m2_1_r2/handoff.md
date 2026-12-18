# Handoff Report: `reviewer_m2_1_r2` (`M2_data_detalles_venta` — Review Focus 1)

## Review Summary

**Verdict**: **APPROVE**

**Overall Risk Assessment** (Adversarial): **LOW** (two minor, low-probability `RunPython` edge cases noted below for optional hardening; no critical/major defects or integrity violations found).

---

## 1. Observation

### 1.1 Environment, Git & Versionamiento Checks
- `git rev-parse main` -> `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched; matches `PROJECT.md`).
- `git rev-parse --abbrev-ref HEAD` -> `docs/mej-005-pagos`.
- `python3 scripts/versionamiento.py check` -> exit code `0`, output: `Versión consistente: 5.28.1`.
- `python3 -m unittest discover -s tests -p 'test_versionamiento.py'` -> exit code `0`, output: `Ran 22 tests in 3.290s — OK`.
- `/usr/bin/python3` does not have `django` installed (`worker_m2_schema_settings/handoff.md` §1 reported `ModuleNotFoundError: No module named 'django'`, and `find /home/patrick /opt /usr/local -maxdepth 4 -name "pytest" -o -name "django-admin"` returned empty).

### 1.2 `autenticacion/models.py` <-> `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`
- AST parsing succeeded on `autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py`, and `autenticacion/tests.py`.
- Custom AST parity check between `models.py` and `0020`:
  - Total constraints in `models.py`: **25** (7 pre-existing `UniqueConstraint`s from `0014`, `0017`, `0018`, `0019` + 18 new constraints).
  - Pre-existing `Venta.venta_operacion_unica` (`autenticacion/models.py:477`) is preserved alongside `venta_total_no_negativo` (`line 478`).
  - `AddConstraint` operations in `0020`: **18** (`15 CheckConstraint`s + `3 UniqueConstraint`s). Set differences `(model_new - mig)` and `(mig - model_new)` are both `set()`.
  - `AddIndex` operations in `0020`: **11**. Set differences `(model_indexes - mig_indexes)` and `(mig_indexes - model_indexes)` are both `set()`.
  - Every `CheckConstraint` in both `models.py` and `0020` uses Django 6.0 `condition=` kwarg (zero `check=` kwargs).
  - Longest constraint/index name length is `37` characters (`favorito_producto_o_paquete_exclusivo`, `recorrido_publicado_unico_por_paquete`), well within PostgreSQL's 63-character limit.
- `AlterField` parity in `0020`:
  - Phase 1 (`lines 102-111`): `detalles_venta.producto` and `detalles_venta.paquete` altered from `IntegerField()` (`0001_initial.py:266-267`) to `IntegerField(blank=True, null=True)`.
  - Phase 3 (`lines 115-138`): altered to `ForeignKey(blank=True, db_column='producto'/'paquete', null=True, on_delete=django.db.models.deletion.PROTECT, related_name='detalles_venta', to='autenticacion.productos'/'paqueteturistico')`, matching `models.py:512-513`.
  - Phase 4 (`lines 140-185`): `on_delete=PROTECT` on `venta.usuario`, `solicitudretiro.usuario`, `paqueteturistico.agencia`, `productos.categorias`, `productos.proveedor`, matching `models.py:488, 592, 274-279, 393, 394`.
- `ExperienciaCalificacion.detalle_venta` (`models.py:575`) remains `ForeignKey(..., related_name='calificacion')` with `UniqueConstraint(fields=['detalle_venta'], name='exp_calificacion_unica_detalle')`, preserving `.calificacion.first()` callers in `autenticacion/vistas_experiencias.py:149, 254`.
- `0020` `RunPython(limpiar_datos_previos, revertir_nulos_detalles)` (`lines 8-91`):
  - `limpiar_datos_previos` handles `<= 0` and orphaned `Detalles_Venta` IDs, deletes invalid XOR `Items` and fixes `Items.cantidad <= 0`, deletes null-both `Favoritos`, splits dual-FK `Favoritos`, deduplicates `Favoritos` (`Min('id')`), and deduplicates `ExperienciaCalificacion` (`Max('id')`).
  - `revertir_nulos_detalles` sets `producto=None -> 0` and `paquete=None -> 0` at Phase 2 backwards while `producto`/`paquete` are still nullable `IntegerField`s, before Phase 1 backwards restores `NOT NULL`.

### 1.3 `amazoniaviva/settings.py` (`DATABASES` & Security Defaults)
- `lines 171-199`: `_default_db` parses `DATABASE_URL` or builds PostgreSQL dict from env vars (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_HOST`, `DB_PORT`).
- `lines 184-197`: `CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, `connect_timeout`, and `options` (`-c statement_timeout=... -c lock_timeout=...`) are applied ONLY when `_default_db.get('ENGINE') in {'django.db.backends.postgresql', 'django.db.backends.postgresql_psycopg2'}`.
- Existing `OPTIONS` (e.g., `sslmode` or `options` from `DATABASE_URL`) are copied via `dict(_default_db.get('OPTIONS') or {})`, `setdefault('connect_timeout', ...)` avoids overwriting URL-supplied values, and `_existing_opts` is preserved before appending `_timeout_opts`.
- `git diff amazoniaviva/settings.py` confirms no security defaults (`SECRET_KEY`, `DEBUG`, `CHECKOUT_MODE`, `ALLOW_WITHDRAWALS`, `SECURE_*`, `CORS_*`) were altered.

### 1.4 `autenticacion/tests.py`
- All 4 updated `Detalles_Venta.objects.create(...)` sites:
  - `SecurityTests.paid_detail` (`lines 58-60`): passes `producto=self.producto, paquete=None`.
  - `ConcurrencyTests.test_two_withdrawals_cannot_overcommit_balance` (`lines 435-437`): passes `producto=self.producto, paquete=None`.
  - `RecorridosGpsTests.reserva` (`lines 949-952`): passes `producto=None, paquete=self.paquete`.
  - `GrupoRecorridoTests.reservar` (`lines 1190-1193`): passes `producto=None, paquete=paquete`.
- `DataIntegrityAndReportsTests` (`lines 1364-1575`):
  - All 20 `assertRaises(IntegrityError)` blocks use `with self.assertRaises(IntegrityError), transaction.atomic():` (`lines 1393, 1400, 1405, 1416, 1421, 1428, 1430, 1432, 1434, 1437, 1442, 1447, 1453, 1461, 1465, 1475, 1477, 1479, 1481, 1490`), with `assertRaises` outer and `transaction.atomic()` inner (safe on PostgreSQL).
  - Tests cover `select_related` 1-query check, all 15 `CheckConstraint`s, all 3 new `UniqueConstraint`s, `ProtectedError` on `turista`, `proveedor`, `agencia`, `producto`, `paquete`, and `ExportarDespachoProveedorAPIView` (`XLS`, `PDF`, `CSV`, XML escaping for `& < >`).

---

## 2. Quality Findings & Adversarial Challenges

### Verified Claims
- 1:1 AST parity (`models.py` <-> `0020`: 18 `AddConstraint`, 11 `AddIndex`, 7 `AlterField`, 7 pre-existing `UniqueConstraint`s preserved) -> verified via Python AST script -> **PASS**.
- Django 6.0 `CheckConstraint(condition=...)` syntax & `<= 63`-char names -> verified via AST script -> **PASS**.
- `settings.py` SQLite isolation & PostgreSQL `OPTIONS`/`sslmode` preservation & untouched security defaults -> verified via `view_file` + `git diff` -> **PASS**.
- `tests.py` 4 `Detalles_Venta.objects.create` updates + 20 `transaction.atomic()`-wrapped `IntegrityError` assertions -> verified via `view_file` -> **PASS**.
- `versionamiento.py check` & `test_versionamiento.py` & `git rev-parse main` -> verified via `run_command` -> **PASS**.

### [Minor] Edge Case 1 — `Favoritos.objects.get_or_create` in `0020` `limpiar_datos_previos` (`lines 42-51`)
- **Assumption challenged**: `limpiar_datos_previos` splits dual-FK `Favoritos` rows (`producto` and `paquetes` both non-null) using `get_or_create(...)` BEFORE deduplicating single-FK `Favoritos` rows (`lines 53-73`).
- **Attack scenario**: If a legacy database has BOTH (a) duplicate single-FK rows for `(usuario_id=U, producto_id=P, paquetes_id=None)` AND (b) a dual-FK row `(usuario_id=U, producto_id=P, paquetes_id=Q)`, `get_or_create` at line 45 calls `.get()` before any unique constraint exists and raises `Favoritos.MultipleObjectsReturned`, aborting migration `0020`.
- **Blast radius**: Low probability in practice because `autenticacion/views.py:877` (`FavoritoView.post`) already rejected dual-FK requests with HTTP 400.
- **Mitigation**: Optional hardening — replace `get_or_create(...)` with `if not Favoritos.objects.using(db_alias).filter(...).exists(): Favoritos.objects.using(db_alias).create(...)` (or run deduplication before and after).

### [Minor] Edge Case 2 — `Detalles_Venta` with two valid positive non-orphan IDs in `0020` (`lines 17-30`)
- **Assumption challenged**: `limpiar_datos_previos` assumes no legacy `Detalles_Venta` row has both a valid existing `producto > 0` AND a valid existing `paquete > 0`.
- **Attack scenario**: A manually inserted or legacy corrupt row with both valid `producto` and valid `paquete` would survive lines 18-29 and cause Phase 6 `AddConstraint(detalles_venta_un_solo_tipo)` to fail.
- **Blast radius**: Low (no application path creates dual-reference `Detalles_Venta` rows), and failing loudly prevents silent loss of financial line-item attribution.
- **Mitigation**: Accept risk (and run `python manage.py auditar_operaciones` prior to `migrate` in production).

### Coverage Gaps / Unverified Items
- **Live Django runtime execution** (`manage.py check`, `makemigrations --check --dry-run`, `migrate` forward/backward on SQLite and PostgreSQL, `manage.py test autenticacion`) — **risk level: medium** — cannot execute on host shell due to missing `django` package; must be executed in Docker/CI runtime during M2/M7 verification.
- **Cross-check with `M2` Part B (`worker_m2_callers_reports`)** — `DataIntegrityAndReportsTests.test_exportar_despacho_proveedor_xls_pdf_csv_y_escape_xml` depends on `vistas_reportes.py` XML escaping (reviewed separately by Focus 2).

---

## 3. Logic Chain

1. Observation 1.2 confirms exact structural parity between `models.py` and `0020` across all fields, `on_delete=PROTECT` policies, `CheckConstraint(condition=...)`, `UniqueConstraint`, and `Index` definitions, with `venta_operacion_unica` preserved and all names `<= 37` chars.
2. Observation 1.2 + §2 show `0020`'s 6-phase ordering (`AlterField` nullable int -> `RunPython` cleanup -> `AlterField` FK with `db_column` -> `on_delete=PROTECT` -> `AddIndex` -> `AddConstraint`) handles empty tables, orphan IDs, and reverse migration (`0020` -> `0019`) cleanly; the two `RunPython` edge cases are low-probability legacy data scenarios.
3. Observation 1.3 proves `DATABASES` pooling and timeouts apply strictly to PostgreSQL engines while preserving `sslmode` / existing `OPTIONS`, leaving SQLite and all security defaults untouched.
4. Observation 1.4 confirms all 4 legacy `Detalles_Venta` creation sites and all 20 `IntegrityError` checks in `DataIntegrityAndReportsTests` are properly updated and `transaction.atomic()`-safe.
5. Observation 1.1 confirms `main` is untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`) and `versionamiento.py` checks pass.

---

## 4. Caveats

1. Host `/usr/bin/python3` lacks `django` and `requirements.txt` packages, so all Django-runtime commands (`manage.py check`, `makemigrations --check --dry-run`, `migrate`, `manage.py test autenticacion`) are statically/AST-verified here and still require live execution in the Docker/CI Python environment.
2. This review covers M2 Focus 1 only (`models.py`, `0020_*`, `settings.py` `DATABASES`, `tests.py`); caller updates and `vistas_reportes.py` belong to Focus 2.

---

## 5. Conclusion

**Verdict: APPROVE**. `autenticacion/models.py`, `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`, `amazoniaviva/settings.py` (`DATABASES`), and `autenticacion/tests.py` satisfy all M2 Part A requirements and interface contracts with zero critical or major findings. Proceed to live Django validation in Docker/CI once Focus 2 completes.

---

## 6. Verification Method

Run in the project's Docker/CI Python environment (`requirements.txt` installed):
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py sqlmigrate autenticacion 0020
python manage.py migrate
python manage.py migrate autenticacion 0019
python manage.py migrate
python manage.py test autenticacion --noinput
python3 scripts/versionamiento.py check
python3 -m unittest discover -s tests -p 'test_versionamiento.py'
git rev-parse main  # must equal 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```
**Invalidation conditions**: Non-empty output from `makemigrations --check --dry-run`, any failure in `migrate` forward/backward, any `IntegrityError`/`ProtectedError`/`FieldError` failure in `autenticacion` tests, `TypeError` with `DATABASE_URL=sqlite:///:memory:`, or any change to `git rev-parse main`.
