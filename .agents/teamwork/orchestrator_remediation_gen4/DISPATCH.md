# DISPATCH — orchestrator_remediation_gen4

## 2026-12-04T23:31:27Z
From: `bd7a7998-696a-4888-91a6-1cc13197833d` (Sentinel)

Implementar la hoja de ruta en tres oleadas para resolver los bloqueadores críticos (`P0`) y riesgos altos (`P1`) identificados en el diagnóstico de preparación para producción de Amazonia Viva (`v5.28.1`), dejando el repositorio listo para subir a producción y comenzar con la publicidad.

- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva`
- Integrity mode: development
- Critical Git Constraint: No tocar ni alterar la rama `main` tal como está ahora (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Realizar todos los cambios sobre `docs/mej-005-pagos`.
- Generation 4 Resume Instructions:
  1. Read `orchestrator_remediation_gen3/handoff.md`, `PROJECT.md`, `GATE_STATUS.md`.
  2. Execute **M3 Iteration 2** to resolve `reviewer_m3_1`'s `REQUEST_CHANGES` (`autenticacion/tests.py:235-245` `test_partial_cart_preserved`, plus minor notes in `schemas.py:16` and `compras.py:115`) and close `M3_checkout_wompi_tz` (`PASS`).
  3. Proceed through `M4_liquidacion_catalogo_carrito`, `M5_auth_legal_mocks`, `M6a_p1_backend_ops` / `M6b_p1_frontend`, and `M7_validation_certification`, handing off cleanly to gen5 at 16 spawns.
