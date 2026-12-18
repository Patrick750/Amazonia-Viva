# BRIEFING — 2026-12-04T23:32:00Z

## Mission
Independently review and adversarially challenge M3 Focus 1 (Schema `0021`, Checkout/Cart, Wompi Lifecycle, Timezone & Tests) on `docs/mej-005-pagos` without modifying any repo files or `main`.

## 🔒 My Identity
- Archetype: reviewer_m3_1 (teamwork_reviewer)
- Roles: reviewer, critic
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/
- Original parent: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Milestone: M3_checkout_wompi_tz
- Instance: 1 of 1

## 🔒 Key Constraints
- Review-only — do NOT modify implementation code or any repository source files
- Do NOT touch `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Write `progress.md` and `handoff.md` in working directory with explicit `**Verdict**: **APPROVE**` or `**Verdict**: **REQUEST_CHANGES**`

## Current Parent
- Conversation ID: 21bf12be-0ab1-413a-9894-5cc4215bee35
- Updated: 2026-12-04T23:32:00Z

## Review Scope
- **Files to review**: `autenticacion/models.py`, `autenticacion/migrations/0021_venta_envio_campos.py`, `autenticacion/schemas.py`, `autenticacion/compras.py`, `autenticacion/wompi.py`, `autenticacion/vistas_pagos.py`, `autenticacion/urls.py`, `amazoniaviva/settings.py`, `autenticacion/management/commands/expirar_pedidos.py`, `autenticacion/tests.py`
- **Interface contracts**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen3/PROJECT.md`
- **Review criteria**: Correctness, schema/migration parity, concurrency/lock safety, idempotency, adversarial edge cases, test validity

## Review Checklist
- **Items reviewed**: All 10 files in Focus 1 inspected; AST, versionamiento, unit tests, git refs, and runtime availability verified
- **Verdict**: REQUEST_CHANGES
- **Unverified claims**: Full Django test execution (`manage.py check/test/makemigrations`) cannot execute locally due to missing `django` package in host sandbox

## Attack Surface
- **Hypotheses tested**: Migration parity (`0021` vs `models.py`), `normalizar_envio` boundary inputs, `huella` collision/retry semantics, `limpiar_carrito_por_venta` partial cart & Wompi `APPROVED`/`DECLINED`/`VOIDED`, `checkout_url` UTC `Z` under `America/Bogota`, lock ordering across `procesar_compra`/`liberar_pedido`/`wompi.procesar_evento`/`expirar_pedidos`, test execution correctness
- **Vulnerabilities found**: 1 Major bug in `autenticacion/tests.py:235-245` (`test_partial_cart_preserved` will fail 400 != 201 due to `pendiente_igual` guard); 2 Minor/Low adversarial observations (lock inversion window when `procesar_compra` auto-releases expired order before new product locks; `EnvioCompraSerializer.apto` missing `allow_null=True`)
- **Untested angles**: Live PostgreSQL + Django 6.0.2 runtime execution of migrations and test suite

## Key Decisions Made
- Issuing `REQUEST_CHANGES` due to the deterministic failure in `autenticacion/tests.py:235-245` (`test_partial_cart_preserved`).

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/progress.md` — Heartbeat log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m3_1/handoff.md` — Final review report
