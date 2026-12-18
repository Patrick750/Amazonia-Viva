# BRIEFING — 2026-12-10T19:46:13Z

## Mission
Investigate `reviewer_m5_1` Finding 1 (`EmailNotVerifiedError` boolean coercion in DRF) and Finding 3 (`CredentialsThrottle` non-dict `request.data` guard) for `M5_auth_legal_mocks` Iteration 2, and specify exact fixes.

## 🔒 My Identity
- Archetype: teamwork_explorer
- Roles: explorer, synthesizer
- Working directory: /home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_1/
- Original parent: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Milestone: M5_auth_legal_mocks (Iteration 2)

## 🔒 Key Constraints
- Read-only investigation — do NOT implement or modify any repo files
- Report via `handoff.md`, update `progress.md`, and send message to `34e6718c-050d-421c-bc0d-56c8b2a6d225`

## Current Parent
- Conversation ID: 34e6718c-050d-421c-bc0d-56c8b2a6d225
- Updated: 2026-12-10T19:46:13Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `reviewer_m5_1/handoff.md`, `orchestrator_remediation_gen5/PROJECT.md`, `autenticacion/serializers.py:135-210`, `autenticacion/views.py:1-155,215-265,320-360,1835-1860`, `amazoniaviva/settings.py:160-260`, `autenticacion/tests.py:140-175,2775-3130,3185-3340`, `frontend_project/src/views/login.vue:1-150`, `autenticacion/throttles.py:1-55`, `requirements.txt:1-41`
- **Key findings**:
  1. `EmailNotVerifiedError` inherits DRF `APIException.__init__`, which converts `False` to `ErrorDetail('False')` (truthy `str`), breaking `tests.py:2818` and returning `"False"` in JSON. Overriding `EmailNotVerifiedError.__init__` to call `super().__init__` and restore `bool` values in `self.detail` fixes the root cause cleanly without private DRF imports.
  2. `CredentialsThrottle.allow_request` (`autenticacion/throttles.py:18`) calls `request.data.get('email')` without `isinstance(request.data, dict)`, raising `AttributeError` on JSON array `[]` or primitive bodies.
- **Unexplored areas**: Live Django runtime execution (Django/DRF not installed in local sandbox).

## Key Decisions Made
- Recommend overriding `EmailNotVerifiedError.__init__` in `autenticacion/serializers.py` (after `super().__init__`, restore `bool` entries on `self.detail`) rather than catching in `Login.post` only or importing private `_get_error_details`.
- Recommend tightening `autenticacion/tests.py:2818` with `self.assertIs(blocked.data['email_verificado'], False)` and `self.assertIs(blocked.json()['email_verificado'], False)`.
- Recommend guarding `autenticacion/throttles.py:18` with `elif isinstance(request.data, dict) and request.data.get('email'):` plus adding a non-dict payload test.

## Artifact Index
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_1/DISPATCH.md` — Dispatch log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_1/BRIEFING.md` — Working memory
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_1/progress.md` — Heartbeat log
- `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m5_i2_1/handoff.md` — Final 5-component investigation & fix specification
