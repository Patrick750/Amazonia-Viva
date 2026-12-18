# BRIEFING — 2026-11-21T22:23:00Z

## Mission
Update all `Detalles_Venta` callers across 9 owned backend files for the nullable ForeignKey migration (`M2_data_detalles_venta` Part B), harden `FavoritoView`, and harden `ExportarDespachoProveedorAPIView` + `ExportarManifiestoBase._export_pdf` in `vistas_reportes.py`.

## 🔒 My Identity
- Archetype: teamwork_worker
- Roles: implementer, qa, specialist
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/
- Original parent: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Milestone: M2_data_detalles_venta (P0-08) — Part B

## 🔒 Key Constraints
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.
- Exclusive File Ownership: ONLY edit `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, `autenticacion/management/commands/auditar_operaciones.py`, `autenticacion/management/commands/seed_ventas.py`, `autenticacion/management/commands/seed_compras_agencias.py`.
- Do NOT edit `models.py`, `migrations/`, `settings.py`, or `tests.py`.
- Keep raw SQL subqueries `dv.producto` / `dv.paquete` in `views.py` AS-IS (matching `db_column='producto'`/`'paquete'`).
- Do NOT implement M3 `Pagado` filters, M3 `VOIDED` stock restore, or M5 changes.

## Current Parent
- Conversation ID: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
- Updated: 2026-11-21T22:23:00Z

## Task Summary
- **What to build**: FK-compatible `Detalles_Venta` writes/lookups/reads across 9 owned files, `FavoritoView` defensive XOR/duplicate handling, `vistas_reportes.py` validation + XML escaping + `det.producto_id`.
- **Success criteria**: Zero remaining `0`-sentinels, `__gt=0`, or `int`-expecting `.producto`/`.paquete` reads; valid Python AST; `versionamiento.py check` passes; `main` untouched.
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- **Code layout**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`

## Key Decisions Made
- Preserved raw SQL `dv.producto`/`dv.paquete` subqueries in `views.py` (`267,275,647,648,655,800,801`) matching `db_column='producto'`/`'paquete'`.
- Used `*_id` reads, `select_related('paquete')`, and `.filter(pk=...).first()` guards across callers to eliminate `TypeError`, dict-key mismatches, and N+1 queries.
- Hardened `FavoritoView.post` with XOR, positive-int parsing, existence check (404), and `IntegrityError` fallback on duplicate race.
- Hardened `ExportarDespachoProveedorAPIView.post`, `ExportarVentasGlobalesMensualAPIView.post`, and `ExportarManifiestoBase` (`_safe_filename` + `xml.sax.saxutils.escape`).

## Change Tracker
- **Files modified**: `compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py`, `auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`.
- **Build status**: `ast.parse` OK (9/9), `versionamiento.py check` OK (`5.28.1`), grep checks 0 matches.
- **Pending issues**: Django runtime not installed in container `/usr/bin/python3`; live `manage.py test` runs at integration/CI gate.

## Quality Status
- **Build/test result**: AST + versionamiento + grep checks PASS; Django test suite pending Django environment.
- **Lint status**: Clean syntax; no style issues introduced.
- **Tests added/modified**: N/A (`tests.py` owned by `worker_m2_schema_settings`)

## Loaded Skills
- None

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/progress.md` — Liveness heartbeat
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/handoff.md` — Final 5-component handoff report
