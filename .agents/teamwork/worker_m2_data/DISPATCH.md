## 2026-11-21T21:18:49Z
Assigned as `worker_m2_data` (`teamwork_worker`) for Milestone `M2_data_detalles_venta` (`P0-08` + `P1-07`).
Parent orchestrator ID: `38cc2f6a-fd61-4a9e-a073-3e60cf1511a0`.
Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m2_data/`.
CRITICAL GIT CONSTRAINT: NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only.

Scope:
1. `autenticacion/models.py`: Convert `Detalles_Venta.producto` and `Detalles_Venta.paquete` to `ForeignKey` (`db_column='producto'`/`'paquete'`, `on_delete=models.PROTECT, null=True, blank=True, related_name='detalles_venta'`); keep `ExperienciaCalificacion.detalle_venta` as `ForeignKey(..., related_name='calificacion')` with `UniqueConstraint`; apply all `CheckConstraint(condition=..., name=...)`, partial `UniqueConstraint`s on `Favoritos`, `Index`es, and `on_delete=models.PROTECT` per `explorer_m2_models/handoff.md` §4.1.
2. `autenticacion/migrations/0020_detalles_venta_fk_constraints_indices.py`: 3-phase migration from `0019_ubicacion_compartida` per `explorer_m2_models/handoff.md` §4.2, matching `models.py` 100% for Django 6.0.2 `makemigrations --check --dry-run`.
3. Update all callers of `Detalles_Venta.producto`/`.paquete` per `explorer_m2_callers/handoff.md` §1.2 and `explorer_m2_models/handoff.md` §1.2 (`compras.py`, `operaciones_pedidos.py`, `wompi.py`, `views.py`, `vistas_experiencias.py`, `vistas_reportes.py:269`, `auditar_operaciones.py`, `seed_ventas.py`, `seed_compras_agencias.py`, `tests.py`), plus `FavoritoView` clean HTTP 200/400 handling. Stay strictly within M2 scope.
4. `autenticacion/vistas_reportes.py`: harden `ExportarDespachoProveedorAPIView`, escape XML in `ExportarManifiestoBase._export_pdf`, fix `ExportarVentasGlobalesMensualAPIView:269`.
5. `amazoniaviva/settings.py`: update `DATABASES` block only per `explorer_m2_db_tests/handoff.md` §2.1.
6. `autenticacion/tests.py`: update 4 `Detalles_Venta.objects.create` calls (`58, 435, 949, 1190`), add `DataIntegrityAndReportsTests(TestCase)` with `with transaction.atomic():` around `assertRaises(IntegrityError)`.
7. Run all runnable validations and write `handoff.md` + notify parent.
