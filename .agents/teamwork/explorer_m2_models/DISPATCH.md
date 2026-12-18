# Dispatch — explorer_m2_models (`M2_data_detalles_venta`)
Working dir: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models`
Original request: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md`
Scope: `M2_data_detalles_venta` (`P0-08`, `P1-07`) — Models, constraints, `on_delete`, and migration `0020`.
## 2026-11-21T21:07:08Z
Sender: 38cc2f6a-fd61-4a9e-a073-3e60cf1511a0
Milestone: M2_data_detalles_venta (P0-08 + P1-07)
Tasks:
1. Inspect autenticacion/models.py and migrations 0001..0019 to verify exact current column definitions and DB names for Detalles_Venta.producto and Detalles_Venta.paquete.
2. Design exact ForeignKey fields (producto, paquete), db_column/column rename strategy, null=True, blank=True, on_delete, and safe handling of existing integer values (including orphaned IDs or 0) in migration 0020 for SQLite and PostgreSQL.
3. Check Django 6.0.2 syntax for CheckConstraint, UniqueConstraint, and models.Index; identify exact constraints needed across Productos, PaqueteTuristico, Detalles_Venta, Venta, SolicitudRetiro, Favoritos, ExperienciaCalificacion, etc.
4. Inspect on_delete=CASCADE on Venta.usuario, SolicitudRetiro.usuario vs PROTECT on EventoPago, CambioEstadoRetiro, Detalles_Venta, etc., and recommend exact safe on_delete values and null=True adjustments.
5. Design the complete exact autenticacion/migrations/0020_*.py operations and verify no missing fields or incompatible migration ops.
Write structured findings to handoff.md and notify parent.
