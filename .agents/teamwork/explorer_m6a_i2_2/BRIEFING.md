# BRIEFING — 2026-12-12T15:21:00Z

## Mission
Investigate `reviewer_m6a_1/handoff.md` Major Finding 3 (`autenticacion/throttles.py`) and Minor Finding 5 (`autenticacion/views.py` & `views_productos.py` `request.data` dict guards), verify git branch state, and produce a concrete line-numbered remediation plan for `worker_m6a_i2`.

## 🔒 My Identity
- Archetype: `teamwork_explorer`
- Roles: Investigation, Synthesis
- Working directory: `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i2_2/`
- Original parent: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Milestone: `M6a_p1_backend_ops` (Iteration 2)

## 🔒 Key Constraints
- Read-only investigation — do NOT modify source code or git state
- NEVER touch, checkout, merge, rebase, reset, or rewrite history on `main` (`8702a23c5ea4a8b9e0f38eb15a87c6438f16cdc7`)
- Active working branch: `docs/mej-005-pagos`
- Write metadata only to `/home/patrick/Documentos/Proyectos/Amazonia-Viva/.agents/teamwork/explorer_m6a_i2_2/`

## Current Parent
- Conversation ID: `11ae8c99-d735-49da-9ef3-9917475855e1`
- Updated: 2026-12-12T15:19:02Z

## Investigation State
- **Explored paths**: `ORIGINAL_REQUEST.md`, `PROJECT.md`, `reviewer_m6a_1/handoff.md`, `autenticacion/throttles.py`, `amazoniaviva/settings.py`, `amazoniaviva/urls.py`, `autenticacion/tests.py`, `autenticacion/views.py`, `autenticacion/views_productos.py`, `autenticacion/compras.py`, `autenticacion/vistas_pagos.py`, `autenticacion/wompi.py`, `autenticacion/serializers.py`, `autenticacion/serializers_productos.py`, `autenticacion/vistas_recorridos.py`, `autenticacion/vistas_liquidacion.py`, `autenticacion/urls.py`, `frontend_project/nginx.conf`.
- **Key findings**:
  1. `autenticacion/throttles.py:51-54` parses all XFF hops including untrusted leftmost entries; should parse only `candidates[-trusted_proxies:]` (unwrapping `ipv4_mapped` and normalizing IPv6/IPv4).
  2. `autenticacion/views.py:412,444` (`NewPack.post`, `UpdatePack.put`), `autenticacion/views_productos.py:59,93` (`ProductosAPIView.post`, `ProductoDetalleAPIView.put`), and `autenticacion/views.py:2096` / `autenticacion/compras.py:87` (`ProcesarPagoView.post` / `procesar_compra`) lack `isinstance(request.data, dict)` guards; `views_productos.py:61,95` also calls `.getlist()` directly on `request.data` (fails on JSON `dict`).
- **Unexplored areas**: None within assigned scope.

## Key Decisions Made
- Recommend parsing only `candidates[-trusted_proxies:]` in `CredentialsThrottle.get_ident`, unwrapping `ipv4_mapped`, normalizing `REMOTE_ADDR`, and preserving fallback to `str(remote_ip)` or `'unknown'`.
- Recommend adding `isinstance(request.data, dict)` guards (and `hasattr(request.data, 'getlist')` in `views_productos.py`) across all non-serializer dict-accessing endpoints.

## Artifact Index
- `.agents/teamwork/explorer_m6a_i2_2/DISPATCH.md` — Dispatch log
- `.agents/teamwork/explorer_m6a_i2_2/BRIEFING.md` — Persistent working memory
- `.agents/teamwork/explorer_m6a_i2_2/progress.md` — Liveness heartbeat
- `.agents/teamwork/explorer_m6a_i2_2/handoff.md` — Final 5-component remediation plan
