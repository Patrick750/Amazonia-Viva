## 2026-12-04T23:25:54Z
You are `challenger_m3_1` (`teamwork_challenger`).
Your working directory is: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_1/`
Write your `progress.md` and final `handoff.md` inside your working directory.

CRITICAL RULES:
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md` and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m3_backend_r3/handoff.md`.
3. CRITICAL GIT CONSTRAINT: Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Do NOT modify any repository source files.

TASK (M3 Empirical Challenger 1 — Backend Logic, Edge Cases, AST & Schema Parity):
Write and run empirical verification scripts (Python AST, regex, and isolated unit assertions on extracted logic) without modifying repo source files:
1. Verify AST parity between `autenticacion/models.py` (`Venta` `envio_*` fields) and `autenticacion/migrations/0021_venta_envio_campos.py` (dependency on `0020_detalles_venta_fk_constraints_indices`, field types/lengths/defaults).
2. Stress-test extracted `normalizar_envio` and `huella` edge cases (`producto` vs tour-only, whitespace-only strings, `None` `apto`, `'Otra'` city, >max_length inputs, dict/non-dict payloads, changed shipping address altering `huella`).
3. Stress-test extracted `wompi.checkout_url` expiration timestamp conversion when `vence_en` is loaded in `-05:00` (`ZoneInfo('America/Bogota')`) vs `+00:00` — verify it ALWAYS ends in `Z` and never `-05:00`.
4. Verify `wompi.py` `VOIDED` transition logic (`Pendiente de Empaque` stock restore only, `Cancelado`/`Entregado` no double-restore, product `'Reembolsado'` vs package `'Reembolso'`, `ReservaFecha` deletion, lock ordering).
5. Scan all non-migration `.py` files under `amazoniaviva/` and `autenticacion/` (excluding `vistas_liquidacion.py` & `tests.py`) for any remaining `timezone.now().date()`, `date.today()`, `.fecha.date()`, or raw `.strftime` UTC traps, and check `ExportarManifiestoBase._export_pdf` `colWidths` sum == `730` and XML `escape()` on all dynamic `Paragraph(...)` calls (including new `envio` columns!).
6. Verify `ast.parse` on all `.py` files, `python3 scripts/versionamiento.py check`, `test_versionamiento.py`, and `git rev-parse main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`).

COMPLETION CRITERIA:
Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m3_1/handoff.md` with explicit `**Verdict**: **CONFIRM**` or `**Verdict**: **REJECT**` (with concrete failure evidence if any bug is found) and message `21bf12be-0ab1-413a-9894-5cc4215bee35`.
