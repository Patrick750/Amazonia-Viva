## 2026-12-12T22:00:24Z
You are `challenger_m7_i2_1` (`teamwork_challenger`) for Milestone `M7_validation_certification` (Iteration 2, Step d — Adversarial Empirical Verification 1).

## Mandatory Reading & Constraints
1. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/ORIGINAL_REQUEST.md` first before starting work.
2. Read `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/orchestrator_remediation_gen8/PROJECT.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/worker_m7_i2/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_1/handoff.md`, `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/reviewer_m7_i2_2/handoff.md`, and `/home/patrick/Documentos/Proyectos/Amazonia-Viva/documentacion/certificacion-produccion.md`.
3. **CRITICAL GIT CONSTRAINT**: Never touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Work on `docs/mej-005-pagos` only. Do NOT modify any project files (write only to your working directory).
4. **Your Working Directory**: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m7_i2_1/` — write `progress.md` (with `Last visited:` UTC timestamp) and `handoff.md` (with **Verdict**: `CONFIRM` or `REJECT`).

## Empirical Adversarial Verification Scope
Independently execute scripts/commands to stress-test and verify:
1. **Citation & Bounds Verification (`documentacion/certificacion-produccion.md`)**:
   - Parse every `<path>:<line_or_range>` reference in `documentacion/certificacion-produccion.md` programmatically against the actual files in the repo, verifying `0` missing files, `0` out-of-bounds line numbers, and exact match of all 22 `autenticacion/tests.py` AST class spans (`4,177` lines, `194` test methods) with zero decorator bleed.
2. **AC1–AC9 & Static Code/Infra/Frontend Invariants**:
   - Run `git rev-parse main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`), `git branch --show-current` (`docs/mej-005-pagos`), `python3 scripts/versionamiento.py check` (`5.28.1`), `python3 -m unittest discover -s tests -v` (`22 tests OK`), Python AST parse (`80` files), `yaml.safe_load` (`4` files), Vue SFC/imports/`STATIC_LINKS` (`115` total / `89` excl. `path:` / `0` unmatched), migration DAG (`0001..0023` single leaf) + `models.py` constraints/indexes parity (`25` / `12`), `git ls-files` exact `19` `.git/index` entries, and GFM markdown link/anchor resolution across `README.md` and `documentacion/*.md`.
3. **Env/Activation/Rollback State-Machine Check**:
   - Empirically verify `.env.example`, `amazoniaviva/settings.py`, `frontend_project/Dockerfile`, `.github/workflows/deploy.yml`, `docker-compose.yml`, `autenticacion/compras.py`, `autenticacion/wompi.py`, and `autenticacion/vistas_pagos.py` against `certificacion-produccion.md` Section 3.2, Compuertas 1–4, Section 5.1 (`PAYMENT_PROVIDER=none` -> `wompi` + `CHECKOUT_MODE=pending`), and Section 5.2.

Write `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/challenger_m7_i2_1/handoff.md` and send a concise summary + verdict (`CONFIRM` or `REJECT`) to `7594137b-3df0-40ab-96aa-751992e2bddc`.
