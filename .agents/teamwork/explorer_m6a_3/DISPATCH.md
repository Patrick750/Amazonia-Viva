## 2026-12-10T20:02:45Z

From: `fd72f5ff-7c2b-4d12-acd9-76736ddae49b` (parent)
Milestone: `M6a_p1_backend_ops` (Wave 3, Step a — Tests, DEBUG=false Compatibility, Docs & Versioning)

Task:
Investigate and produce an exact, line-numbered implementation plan for `worker_m6a` covering:
1. `DEBUG=false` & `check --deploy` compatibility (`amazoniaviva/settings.py`, `autenticacion/tests.py`, `P1-08` / `P1-09`).
2. Test coverage gaps (`autenticacion/tests.py`: `expirar_pedidos`, `DetalleFeedbackView`, upload/ZIP/Excel validation, `DashboardKPIsView` invalid query params, `VerificarEmail`/`ConfirmarPasswordView` non-dict payloads, `M2`–`M4` carry-forward hardening).
3. Documentation & Runbooks (`README.md`, `documentacion/`, `CHANGELOG.md` if any, `scripts/versionamiento.py`, `tests/test_versionamiento.py`, stale info, missing runbooks, keeping `versionamiento.py check` green at `5.28.1`).
