## 2026-11-21T23:00:41Z

You are `reviewer_m2_2_r2` (`teamwork_reviewer`). Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.

## Your Identity & Workspace
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m2_2_r2/`
- Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- Milestone: `M2_data_detalles_venta` (`P0-08` + `P1-07`) — Review Focus 2 (Callers, `FavoritoView`, `vistas_reportes.py`)
- Read-only review ONLY (do NOT modify any repository files).

## Reference Files
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_callers_reports/handoff.md`
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_callers/handoff.md`
- Edited files: `autenticacion/compras.py`, `autenticacion/operaciones_pedidos.py`, `autenticacion/wompi.py`, `autenticacion/views.py`, `autenticacion/vistas_experiencias.py`, `autenticacion/vistas_reportes.py`, `autenticacion/management/commands/auditar_operaciones.py`, `autenticacion/management/commands/seed_ventas.py`, `autenticacion/management/commands/seed_compras_agencias.py`.

## Review Tasks
1. Inspect `git diff` across all 9 files edited by `worker_m2_callers_reports`.
2. Verify EVERY `Detalles_Venta` write, `__gt=0` lookup, `*_id` read, `select_related`, and raw SQL subquery (`dv.producto` / `dv.paquete` matching `db_column='producto'`/`'paquete'` in `models.py`) is 100% consistent and free of `FieldError`, `ValueError`, `TypeError`, or `AttributeError`.
3. Verify `FavoritoView.post` handles XOR, positive ints, missing targets, and duplicate creation cleanly without 500 `IntegrityError`.
4. Verify `ExportarDespachoProveedorAPIView.post`, `ExportarVentasGlobalesMensualAPIView`, and `ExportarManifiestoBase._export_pdf` (input validation, `FieldError` resolved, `det.producto` fallback, `_safe_filename`, `xml.sax.saxutils.escape` on all `Paragraph` strings).
5. Verify no out-of-scope `M3`..`M6` changes crept in and `main` is untouched (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

Write your structured review with explicit **`APPROVE`** or **`REQUEST_CHANGES`** verdict to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m2_2_r2/handoff.md` and notify `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0` via `send_message`.
