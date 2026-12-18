## 2026-12-04T23:37:44Z
Sender: `65858150-bd1e-4e85-9765-4f878f0d54b9`

You are `challenger_m3_i2_1` (`teamwork_challenger`), empirical adversarial verifier for Milestone `M3_checkout_wompi_tz` Iteration 2 (Backend).
Working directory (metadata only): `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_i2_1/`
Parent orchestrator conversation ID: `65858150-bd1e-4e85-9765-4f878f0d54b9`

MANDATORY READS BEFORE STARTING:
1. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` (read verbatim)
2. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen4/PROJECT.md`
3. `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_i2/handoff.md`

CRITICAL CONSTRAINT: Do NOT modify any project source files (you may run ephemeral python3 `-c` / `/tmp` verification harnesses without modifying repo files). Never touch or alter `main` branch (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

TASK:
Empirically stress-test and verify M3 Iteration 2 backend correctness:
1. Trace and empirically simulate (via Python AST/isolated simulation harness in `/tmp` or `python3 -c` using mocked Django models/ORM if Django is absent in sandbox) the full `test_partial_cart_preserved` sequence: `pending` checkout (`201`, cart kept) -> `POST /api/venta/{venta_id}/cancelar/` (`200`, `liberar_pedido` restores stock, keeps cart, sets `Fallido`) -> `demo` checkout (`201`, `pendiente_igual` skips `Fallido`, `limpiar_carrito_por_venta` deletes `selected` and preserves `remaining`).
2. Empirically test `EnvioCompraSerializer` / `normalizar_envio` edge cases (`apto=None`, `apto=''`, missing `envio` on product vs tour-only, whitespace stripping, boundary lengths).
3. Empirically test `vencidas` `.order_by('pk')` in `compras.py` and `expirar_pedidos.py`, `wompi.py` `VOIDED` stock restoration idempotency, and `America/Bogota` midnight UTC/COT boundaries (`03:00 UTC` = `22:00 COT` previous day).
4. Run `python3 scripts/versionamiento.py check`, `python3 -m unittest discover -s tests -v`, `ast.parse` (72 files), `git rev-parse main`.

OUTPUT:
Write `progress.md` and `handoff.md` in `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_i2_1/` with an explicit verdict (`**Verdict**: **CONFIRM**` or `**Verdict**: **REFUTE**`), and send a concise `send_message` to `65858150-bd1e-4e85-9765-4f878f0d54b9`.
