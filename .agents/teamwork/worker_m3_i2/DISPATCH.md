## 2026-12-04T23:35:50Z

You are `worker_m3_i2` (`teamwork_worker`), implementation worker for Milestone `M3_checkout_wompi_tz` Iteration 2.
Working directory (metadata only): `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_i2/`
Parent orchestrator conversation ID: `65858150-bd1e-4e85-9765-4f878f0d54b9`

MANDATORY READS BEFORE STARTING:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` (read verbatim)
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/handoff.md`
4. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_1/handoff.md`
5. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m3_i2_2/handoff.md`

EXCLUSIVE FILE OWNERSHIP:
You may modify ONLY these 4 files (do NOT modify any other project files):
1. `autenticacion/tests.py`
2. `autenticacion/schemas.py`
3. `autenticacion/compras.py`
4. `autenticacion/management/commands/expirar_pedidos.py`

TASK:
Apply the exact M3 Iteration 2 fixes from the Explorer reports:
1. `autenticacion/tests.py:235-245` (`test_partial_cart_preserved`)
2. `autenticacion/schemas.py:16` (`EnvioCompraSerializer.apto`)
3. `autenticacion/compras.py:115-118` (`vencidas`) & `autenticacion/management/commands/expirar_pedidos.py:14`
