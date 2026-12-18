# DISPATCH — explorer_m4_1
Assigned by: `orchestrator_remediation_gen4` (`65858150-bd1e-4e85-9765-4f878f0d54b9`)
Milestone: `M4_liquidacion_catalogo_carrito` (Iteration 1, Step a)
Focus: `P0-06` (`autenticacion/vistas_liquidacion.py`, `frontend_project/src/views/liquidacion.vue`, related tests/models)
## 2026-12-04T23:42:20Z

You are `explorer_m4_1` (`teamwork_explorer`), read-only investigation agent for Milestone `M4_liquidacion_catalogo_carrito` (`P0-06`: Liquidación & Retiros).
Working directory (metadata only): `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_1/`
Parent orchestrator conversation ID: `65858150-bd1e-4e85-9765-4f878f0d54b9`

MANDATORY READS BEFORE STARTING:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` (read verbatim)
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_gen2/INFORME_DIAGNOSTICO.md` (focus on `P0-06` and liquidation findings)
4. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_verdict_gen2/review_verdict_report.md` (focus on `P0-06`)

CRITICAL CONSTRAINT: Read-only exploration ONLY. Do NOT modify any source files. Never touch or alter `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

TASK:
Investigate every backend and frontend defect in `P0-06` (`autenticacion/vistas_liquidacion.py`, `frontend_project/src/views/liquidacion.vue`, `autenticacion/urls.py`, `autenticacion/models.py`, `autenticacion/tests.py`):
1. Read `autenticacion/vistas_liquidacion.py` completely and verify:
   - Available balance calculation (`estados_disponibles`: exclude `'Llegó'`! Should be `['Entregado', 'Realizado', 'Completado']` — check exact model/state choices across `operaciones_pedidos.py` and `views.py`).
   - Refund state mapping (`'Reembolso'` vs `'Reembolsado'` — M3 noted `wompi.py` sets `'Reembolso'` for packages and `'Reembolsado'` for products; verify how `vistas_liquidacion.py` handles `'Reembolso'`/`'Reembolsado'`/`'Devuelto'`).
   - Payout methods alignment (remove `'pse'`; verify `nequi`, `daviplata`, bank transfer fields).
   - `nombre_empresa` vs `first_name` / user display fields.
   - Pagination bounds (`<= 0`, non-integer, overflow).
   - PDF/XML escaping (`xml.sax.saxutils.escape`).
   - `America/Bogota` timezone (`vistas_liquidacion.py:419,472,486,522` — `timezone.now().strftime` -> `timezone.localtime()` per M3 findings).
   - Check `ALLOW_WITHDRAWALS` flag and any throttling/locks (`select_for_update`) in `vistas_liquidacion.py`.
2. Read `frontend_project/src/views/liquidacion.vue` completely and verify:
   - Decimal 100x bug / formatting / numeric `monto` parsing and payload submission.
   - Required fields per method (`numero`/`cuenta`/`titular`, `banco`, `tipo_cuenta`).
   - Response keys mismatch (`retiros_realizados`, `.error`, `.estimado`, etc.).
   - Date formatting (`America/Bogota` / `fechaColombia.js`) and UI error handling.
3. Produce exact file-by-file change specifications and test cases (disjoint backend vs frontend ownership) for the M4 workers.

OUTPUT:
Write `progress.md` and `handoff.md` in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m4_1/`, then send a concise `send_message` to `65858150-bd1e-4e85-9765-4f878f0d54b9`.
