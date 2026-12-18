# BRIEFING — 2026-12-12T15:32:00Z

## Mission
Investigate the `CredentialsThrottle.get_ident` / `test_credentials_throttle_trusted_proxy_ip_extraction` Critical defect and produce a complete line-numbered remediation plan for `M6a_p1_backend_ops` Iteration 3.

## 🔒 My Identity
- Archetype: `teamwork_explorer` (`explorer_m6a_i3_1`)
- Roles: investigation, synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/`
- Original parent: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Milestone: `M6a_p1_backend_ops` (Iteration 3, Step a)

## 🔒 Key Constraints
- Read-only exploration ONLY — do NOT modify source code or git state; only write metadata to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/`.
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`). Active branch is `docs/mej-005-pagos`.

## Current Parent
- Conversation ID: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Updated: 2026-12-12T15:32:00Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `reviewer_m6a_i2_1/handoff.md`, `reviewer_m6a_i2_2/handoff.md`, `autenticacion/throttles.py`, `autenticacion/tests.py:3130-3175,3980-4100`, `amazoniaviva/Dockerfile:1-40`, `amazoniaviva/settings.py:165-195`, `.github/workflows/deploy.yml:75-115`, `docker-compose.yml:1-120`, `documentacion/seguridad-implementada.md:20-50`, `/usr/lib/python3.14/ipaddress.py`.
- **Key findings**: Both Python 3.12+ and 3.14 set `is_private=True, is_global=False` on `203.0.113.5`, `198.51.100.20`, `192.0.2.1`, `2001:db8::1`, causing `throttles.py:61` to trust XFF for `REMOTE_ADDR='203.0.113.5'` and fail `tests.py:4009-4010`. `100.64.0.1` has `is_private=False, is_global=False`. `8.8.8.8` and `::ffff:8.8.8.8` have `is_private=False, is_global=True`. Explicit CIDR helper `_is_trusted_proxy_ip(ip)` simulated 21/21 passing. Git `main` verified at `8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`, branch `docs/mej-005-pagos`.
- **Unexplored areas**: None within read-only scope (live `manage.py test` requires CI/Docker Django+PostgreSQL runtime).

## Key Decisions Made
- Recommend explicit `_TRUSTED_PROXY_NETWORKS` + `_is_trusted_proxy_ip(ip)` in `autenticacion/throttles.py` AND updating `autenticacion/tests.py:4009-4010` to test `'8.8.8.8'`, `'::ffff:8.8.8.8'`, and `'203.0.113.5'`.
- Completed `handoff.md` with line-numbered before/after snippets and verification plan.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/BRIEFING.md` — Persistent working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/progress.md` — Heartbeat log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i3_1/handoff.md` — Hard handoff & remediation plan
