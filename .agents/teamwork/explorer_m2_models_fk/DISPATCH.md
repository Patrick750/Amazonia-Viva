# Dispatch — explorer_m2_models_fk
Milestone: M2_data_detalles_venta (P0-08 & P1-07 Models & Detalles_Venta FK Impact)
Original Request: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md

## 2026-11-21T21:01:58Z
Sender: 308a5c8f-25c8-4389-b0ed-b3354831c667
You are `explorer_m2_models_fk` (`teamwork_explorer`) investigating `M2_data_detalles_venta` (`P0-08` & `P1-07`: `Detalles_Venta` FK conversion, `on_delete`, and cross-codebase impact).
Your working directory is `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m2_models_fk/`.
Project root: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`.

Tasks:
1. Read `autenticacion/models.py` completely (lines 1–600+).
2. Grep EVERY single reference to `Detalles_Venta` and `.producto` / `.paquete` / `producto=` / `paquete=` / `producto__` / `paquete__` across ALL Python files (`autenticacion/*.py`, `autenticacion/management/commands/*.py`, `autenticacion/tests.py`).
   - Map out `Detalles_Venta.producto` & `Detalles_Venta.paquete` conversion from `IntegerField` to `ForeignKey(..., null=True, blank=True, on_delete=models.PROTECT, related_name='detalles_venta')`.
   - Check `on_delete` contradictions (`P1-07`).
3. Write `analysis.md` and `handoff.md` with exact line-by-line before/after mapping, then send a concise `send_message` to `308a5c8f-25c8-4389-b0ed-b3354831c667`.
