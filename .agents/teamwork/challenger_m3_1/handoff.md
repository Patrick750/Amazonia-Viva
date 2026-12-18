# Handoff Report — `challenger_m3_1` (M3 Empirical Challenger 1: Backend Logic, Edge Cases, AST & Schema Parity)

**Verdict**: **CONFIRM**  
**Branch**: `docs/mej-005-pagos` (`main` untouched at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)

---

## Challenge Summary

**Overall risk assessment**: LOW (within static/isolated verification scope; live Django/PostgreSQL runtime still requires CI/Docker execution)

All 6 empirical verification tasks against `worker_m3_backend_r3` passed without finding any reproducible backend defect in AST schema parity, `normalizar_envio` / `huella` edge cases, Wompi UTC `Z` expiration conversion, `VOIDED` transition & lock ordering, timezone/date/PDF safety, or repository/version integrity.

---

## 1. Observation

### 1.1 AST Parity: `Venta.envio_*` vs `0021_venta_envio_campos.py`
- Executed AST comparison between `autenticacion/models.py:491-495` and `autenticacion/migrations/0021_venta_envio_campos.py:8-38`:
  - `dependencies`: `[('autenticacion', '0020_detalles_venta_fk_constraints_indices')]`
  - `envio_nombre`: `models.CharField(max_length=150, blank=True, default='')` — exact match
  - `envio_telefono`: `models.CharField(max_length=30, blank=True, default='')` — exact match
  - `envio_direccion`: `models.CharField(max_length=255, blank=True, default='')` — exact match
  - `envio_apto`: `models.CharField(max_length=120, blank=True, default='')` — exact match
  - `envio_ciudad`: `models.CharField(max_length=100, blank=True, default='')` — exact match

### 1.2 Isolated Stress-Tests: `normalizar_envio` & `huella` (`autenticacion/compras.py:35-61, 105-111`)
- Extracted `normalizar_envio` AST directly from `autenticacion/compras.py` and executed 7 edge-case suites:
  - `T2.1` Tour-only (`requiere_envio=False`): ignores `None`, non-dict (`"not-a-dict"`, `123`, `[]`), or partial dicts and returns `{'nombre': '', 'telefono': '', 'direccion': '', 'apto': '', 'ciudad': ''}` — **PASS**.
  - `T2.2` Physical product (`requiere_envio=True`) with non-dict payloads (`None`, `"str"`, `42`, `["a"]`, `True`): all raise `ValidationError` — **PASS**.
  - `T2.3` Whitespace-only strings (`'   \t\n  '`) for required fields (`nombre`, `telefono`, `direccion`, `ciudad`): all raise `ValidationError` — **PASS**.
  - `T2.4` `apto=None`, `apto=''`, `apto='   '`, and `ciudad='  Otra  '`: normalize cleanly (`apto` -> `''`, `ciudad` -> `'Otra'`, stripped values) — **PASS**.
  - `T2.5` Non-string field values (`int`, `list`, `dict`, `bool`): raise `ValidationError` — **PASS**.
  - `T2.6` Boundary lengths: exact `max_length` (`150/30/255/120/100`) and padded-to-`max_length` succeed; `max_length + 1` raises `ValidationError` — **PASS**.
  - `T2.7` `huella` (`sha256(json.dumps([normalizados, novedades, envio], sort_keys=True).encode())`): invariant under leading/trailing whitespace trimming (`apto=None` vs `apto='  '`) and changes when shipping address changes — **PASS**.

### 1.3 Isolated Stress-Tests: Wompi `checkout_url` Expiration Timestamp (`autenticacion/wompi.py:44`)
- Verified `venta.vence_en.astimezone(dt_timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')` across `ZoneInfo('America/Bogota')` (`-05:00`) and `dt_timezone.utc` (`+00:00`) boundary timestamps (`2026-12-04T23:59:59.999-05:00`, `2026-12-05T00:15:00.123456-05:00`, `2026-12-05T04:59:59+00:00`):
  - Every output matched `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$`, never contained `-05:00` or `+00:00`, and produced identical UTC strings for equivalent Bogota/UTC instants — **PASS**.

### 1.4 `wompi.py` `VOIDED` Transition Logic & Lock Ordering (`autenticacion/wompi.py:124-183`)
- Verified lock acquisition order in `procesar_evento`:
  1. `for user_id in sorted(owners): Usuario.objects.select_for_update().get(pk=user_id)` (`128-129`)
  2. `venta = Venta.objects.select_for_update().get(pk=original.pk)` (`130`)
  3. `venta.detalles_venta.select_for_update().order_by('producto_id', 'paquete_id', 'pk')` (`167`)
  4. `Productos.objects.select_for_update().filter(pk=detalle.producto_id).first()` (`170`) / `PaqueteTuristico.objects.select_for_update().filter(pk=detalle.paquete_id).first()` (`176`)
- Extracted the `elif estado == 'VOIDED' and venta.estado_pago in {'Pagado', 'Simulado'}:` AST branch and executed state-machine simulations:
  - `T4.1` On `Pagado` with mixed details (`Pendiente de Empaque` qty 3, `Cancelado` qty 2, `Entregado` qty 4, package `Confirmado` qty 2): only `Pendiente de Empaque` restored stock (`5 -> 8`), `Cancelado` (`10`) and `Entregado` (`7`) did NOT double-restore, product details transitioned to `'Reembolsado'`, package detail transitioned to `'Reembolso'`, `venta.reservas_fecha_venta.all().delete()` was called once, `venta.estado_pago = 'Reembolsado'`, `venta.estado = 'Cancelado'` — **PASS**.
  - `T4.2` On `Simulado`: restored stock (`4 -> 6`) and marked `'Anulado'`; repeat `VOIDED` on `'Reembolsado'` returned `'Sin cambios'` with no double-restore — **PASS**.

### 1.5 Timezone/Date Scan & `ExportarManifiestoBase._export_pdf` (`autenticacion/vistas_reportes.py:498-606`)
- Scanned all non-migration `.py` files under `amazoniaviva/` and `autenticacion/` (excluding `vistas_liquidacion.py` and `tests.py`):
  - `timezone.now().date()`, `tz.now().date()`, `date.today()`, `datetime.today()`, `.fecha.date()`, `.fecha_subida.date()`, `.vence_en.date()`: **0 matches**.
  - All `datetime.now`/`datetime.utcnow`/`timezone.now` occurrences inspected: all remaining `timezone.now()` calls compare aware datetimes/timestamps or convert via `ZoneInfo(settings.RECORRIDOS_ZONA_HORARIA)`.
  - All `.strftime(` occurrences inspected: `vistas_experiencias.py:79` and `vistas_reportes.py:109, 249, 352` wrap datetimes in `timezone.localtime(...)`; `views.py:1134, 1156, 1168, 1281, 1302, 1314` and `vistas_experiencias.py:282` operate on `date` objects or `TruncMonth('venta__fecha')` (evaluated under `TIME_ZONE = 'America/Bogota'`).
- AST-verified `ExportarManifiestoBase._export_pdf`:
  - `include_shipping=True` (`L564`): `col_widths = [70, 50, 115, 65, 50, 185, 35, 75, 85]`, sum = `730` (9 columns matching 9 headers).
  - `include_shipping=False` (`L579`): `col_widths = [90, 60, 180, 80, 70, 40, 90, 120]`, sum = `730` (8 columns matching 8 headers).
  - Dynamic `Paragraph(...)` calls (`L536` `tour_name`, `L537` `fecha`, `L556` `row['nombre']`, `L559` `envio_texto`, `L562` `row['estado']`, `L571` `row['nombre']`, `L576` `row['estado']`): **100% wrapped in `escape(...)`**.

### 1.6 Repository Syntax, Versionamiento & Git Integrity
- `ast.parse` across all 76 non-venv/non-git `.py` files in the repository: **76/76 parsed cleanly**.
- `python3 scripts/versionamiento.py check`: `Versión consistente: 5.28.1` (exit 0).
- `python3 -m unittest tests/test_versionamiento.py -v`: `Ran 22 tests in 6.555s — OK` (exit 0).
- `git rev-parse main`: `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7` (untouched); `git rev-parse --abbrev-ref HEAD`: `docs/mej-005-pagos`. No repository source files were modified by `challenger_m3_1`.

---

## 2. Logic Chain

1. Schema/migration parity (`Obs 1.1`) proves `0021_venta_envio_campos` cleanly chains onto `0020_detalles_venta_fk_constraints_indices` with identical field names, types, lengths, and defaults to `Venta`.
2. Isolated AST-extracted execution (`Obs 1.2–1.4`) empirically confirms `normalizar_envio`, `huella`, Wompi UTC `Z` conversion, and `VOIDED` stock/state transitions handle adversarial boundary inputs without double-restoration, timezone offset leakage, or stale address hashes.
3. Static codebase sweeps (`Obs 1.5`) confirm zero remaining non-M4 UTC `.date()` / raw `.strftime()` traps and prove `ExportarManifiestoBase._export_pdf` satisfies both the `730pt` table width invariant and XML `escape()` sanitization on every dynamic `Paragraph` including the new `envio` column.
4. Repository-wide AST parsing, versioning checks, and Git branch verification (`Obs 1.6`) confirm clean syntax and strict compliance with the `main`-preservation rule.

---

## 3. Caveats

1. **No Local Django/PostgreSQL/ReportLab Runtime**: Per `worker_m3_backend_r3` and host environment observation, `django`, `reportlab`, and `openpyxl` are not installed in this sandbox (`ModuleNotFoundError: No module named 'django'`), so full ORM/SQL/PDF-rendering tests (`manage.py test autenticacion --noinput`, `makemigrations --check --dry-run`) remain unexecuted locally and must pass in CI/Docker.
2. **Excluded M4 Scope**: `autenticacion/vistas_liquidacion.py` was excluded per task instructions (owned by M4).

---

## 4. Conclusion

**Verdict**: **CONFIRM**

Empirical AST analysis, regex sweeps, and isolated unit stress-tests confirm that the `M3_checkout_wompi_tz` backend remediation implemented on `docs/mej-005-pagos` satisfies all checked contracts, edge cases, and repository constraints, with `main` intact at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`.

---

## 5. Verification Method

Re-run the empirical checks from repo root:
```bash
python3 scripts/versionamiento.py check
python3 -m unittest tests/test_versionamiento.py -v
git rev-parse main  # 8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7
```
And in a Django/PostgreSQL CI or Docker environment:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test autenticacion --noinput
DEBUG=false python manage.py check --deploy --tag security --fail-level WARNING
```

**Invalidation conditions**:
- Any failure in `OperationalPaymentFilterTests`, `TimezoneBogotaTests`, `WompiTests`, or `SecurityTests` under `manage.py test autenticacion --noinput`.
- `makemigrations --check --dry-run` reporting unmigrated model changes.
