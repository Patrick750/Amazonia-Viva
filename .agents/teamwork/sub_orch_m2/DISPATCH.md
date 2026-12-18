# Dispatch — sub_orch_m2 (`M2_data_detalles_venta`)

## 2026-11-21T21:06:00Z
- **Parent Conversation ID**: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`
- **Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/sub_orch_m2`
- **Authoritative Original Request**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
- **Project Scope Document**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen2/PROJECT.md`
- **Diagnostic References**:
  - `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md`
  - `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_backend_gen2_r3/backend_data_report.md`

### Milestone Scope (`M2_data_detalles_venta` — Oleada 1: `P0-08` + `P1-07`)
1. Migrate `Detalles_Venta.producto` and `Detalles_Venta.paquete` (`autenticacion/models.py`) from plain `IntegerField` to `ForeignKey` (`null=True, blank=True, on_delete=models.PROTECT` or `SET_NULL` per codebase compatibility), and audit EVERY reference to `Detalles_Venta.producto` / `.paquete` across `autenticacion/` (`compras.py`, `operaciones_pedidos.py`, `wompi.py`, `vistas_liquidacion.py`, `vistas_reportes.py`, `vistas_experiencias.py`, `views.py`, `serializers.py`, `tests.py`, etc.) so `producto_id` vs `producto` object usage is 100% consistent!
2. Add DB indexes on transactional tables, `CheckConstraint`s (`Productos.stock >= 0`, `Detalles_Venta.cantidad > 0`, monetary amounts `>= 0`), and `UniqueConstraint`s on `Favoritos` and `ExperienciaCalificacion.detalle_venta` (using Django 6.0-compatible `CheckConstraint(condition=..., name=...)` syntax; verify against `requirements.txt` Django 6.0.2!).
3. Resolve `on_delete` conflicts (`Venta.usuario`, `SolicitudRetiro.usuario` vs `PROTECT` on `EventoPago`, `CambioEstadoRetiro`) safely.
4. Create valid linear Django migration `autenticacion/migrations/0020_*.py` (depending on `('autenticacion', '0019_ubicacion_compartida')`), handling safe conversion of existing integer IDs (`producto_id`/`paquete_id` preservation / `SeparateDatabaseAndState` or `AlterField` / data cleanup if needed — examine `0001..0019` migrations to match exact DB column names!).
5. Configure `DATABASES` connection pooling & timeouts (`CONN_MAX_AGE`, `CONN_HEALTH_CHECKS`, PostgreSQL `statement_timeout` only when engine is PostgreSQL so SQLite tests work cleanly) in `amazoniaviva/settings.py`.
6. Fix `ExportarDespachoProveedorAPIView` in `autenticacion/vistas_reportes.py` (`FieldError` on `producto__proveedor_id` / `select_related('producto')` + ReportLab XML `escape()`).
7. Add/update unit tests in `autenticacion/tests.py` covering `Detalles_Venta` FK relationships, constraints, and `ExportarDespachoProveedorAPIView`.

### Critical Constraints
- **NEVER touch `main`** (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on current branch `docs/mej-005-pagos` only.
- **Full 2B Iteration Loop required**: 3 Explorers -> 1 Worker -> 2 Reviewers -> 2 Challengers -> 1 Forensic Auditor (`teamwork_auditor`) -> `GATE_STATUS.md` before reporting back.
- Pass `ORIGINAL_REQUEST.md` path to every subagent.
- Include mandatory integrity warning in Worker dispatch.
- Do NOT touch `M3`..`M7` files/migrations (`0021+` reserved for `M3`, `TIME_ZONE` reserved for `M3`).
